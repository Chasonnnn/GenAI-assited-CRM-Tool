from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy.orm import Session

from app.db.models import (
    AuditLog,
    EntityNote,
    Form,
    FormSubmission,
    IntakeLead,
    InterviewNote,
    LegalHold,
    Organization,
    SurrogateActivityLog,
    Task,
)
from app.services import (
    form_service,
    interview_note_service,
    interview_service,
    ip_service,
    note_service,
    surrogate_service,
    surrogate_status_service,
    task_service,
)
from app.services import google_tasks_sync_service as google
from app.services.record_preservation_service import (
    PreservationDependencyError,
    can_delete_automatically,
    ensure_not_held,
    lock_org_preservation,
)
from tests.test_compliance import _create_archived_donor
from tests.test_interviews import _create_interview
from tests.test_tasks_match_scope import _create_intended_parent, _create_surrogate


def _save(db, record):
    db.add(record)
    db.flush()
    return record


def _hold(db, org_id, kind, entity_id=None, **kwargs):
    return _save(
        db,
        LegalHold(
            organization_id=org_id,
            entity_type=kind,
            entity_id=entity_id,
            reason="Preserve record",
            **kwargs,
        ),
    )


def _task(db, org_id, user_id, **kwargs):
    return _save(
        db,
        Task(
            organization_id=org_id,
            created_by_user_id=user_id,
            owner_type="user",
            owner_id=user_id,
            title="Follow up",
            task_type="other",
            **kwargs,
        ),
    )


@pytest.fixture
def surrogate(db, test_org, test_user, default_stage):
    return _create_surrogate(db, test_org.id, test_user.id, default_stage)


@pytest.mark.asyncio
async def test_held_task_conflict_has_no_deletion_history(
    authed_client, db, test_org, test_user, surrogate
):
    task = _task(db, test_org.id, test_user.id, surrogate_id=surrogate.id)
    _hold(db, test_org.id, "task", task.id)
    response = await authed_client.delete(f"/tasks/{task.id}")
    assert response.status_code == 409
    assert response.json()["detail"] == "Cannot delete a record under legal hold"
    db.flush()
    assert db.get(Task, task.id) is task
    assert not db.query(AuditLog).filter_by(target_id=task.id).first()
    assert not db.query(SurrogateActivityLog).filter_by(surrogate_id=surrogate.id).first()


@pytest.mark.parametrize("kind", ["entity_notes", "note"])
def test_held_note(db, test_org, test_user, surrogate, kind):
    note = _save(
        db,
        EntityNote(
            organization_id=test_org.id,
            entity_type="surrogate",
            entity_id=surrogate.id,
            author_id=test_user.id,
            content="Example",
        ),
    )
    _hold(db, test_org.id, kind, note.id)
    with pytest.raises(PreservationDependencyError):
        note_service.delete_note(db, note)
    assert db.get(EntityNote, note.id) is note


@pytest.mark.parametrize("action", ["interview", "interview_note", "surrogate", "thread"])
def test_interview_holds(db, test_org, test_user, surrogate, action):
    interview = _create_interview(db, test_org.id, surrogate.id, test_user.id)

    def add_note(parent_id=None):
        return _save(
            db,
            InterviewNote(
                organization_id=test_org.id,
                interview_id=interview.id,
                author_user_id=test_user.id,
                transcript_version=1,
                content="Example",
                parent_id=parent_id,
            ),
        )

    note = add_note()
    if action == "interview":
        _hold(db, test_org.id, "interview", interview.id)
        delete, record = interview_service.delete_interview, interview
    else:
        held = add_note(add_note(note.id).id) if action == "thread" else note
        _hold(db, test_org.id, "interview_note", held.id)
        delete, record = interview_note_service.delete_note, note
        if action == "surrogate":
            surrogate.is_archived = True
            db.flush()
            delete, record = surrogate_service.hard_delete_surrogate, surrogate
    with pytest.raises(PreservationDependencyError):
        delete(db, record)
    assert db.get(InterviewNote, note.id) is note


def test_archived_parent_with_type_wide_task_hold(db, test_org, test_user):
    parent = _create_intended_parent(db, test_org.id)
    parent.is_archived = True
    task = _task(db, test_org.id, test_user.id, intended_parent_id=parent.id)
    _hold(db, test_org.id, "task")
    with pytest.raises(PreservationDependencyError):
        ip_service.delete_intended_parent(db, parent)
    assert db.get(Task, task.id) is task


@pytest.mark.parametrize("kind", ["form", "form_submission", "intake_lead", "surrogate"])
def test_application_form_holds(db, test_org, surrogate, kind):
    form = _save(db, Form(organization_id=test_org.id, name="Application"))
    lead = _save(db, IntakeLead(organization_id=test_org.id, full_name="Applicant"))
    submission = _save(
        db,
        FormSubmission(
            organization_id=test_org.id,
            form_id=form.id,
            intake_lead_id=lead.id,
            surrogate_id=surrogate.id,
            answers_json={},
        ),
    )
    records = {
        "form": form,
        "form_submission": submission,
        "intake_lead": lead,
        "surrogate": surrogate,
    }
    _hold(db, test_org.id, kind, records[kind].id)
    with pytest.raises(PreservationDependencyError):
        form_service.delete_form(db, form)
    assert db.get(FormSubmission, submission.id) is submission


def test_form_preserves_promoted_donor(db, test_org):
    donor = _create_archived_donor(db, org_id=test_org.id, suffix=uuid4().hex)
    form = _save(db, Form(organization_id=test_org.id, name="Application", lead_kind="egg_donor"))
    _save(
        db,
        IntakeLead(
            organization_id=test_org.id,
            full_name="Applicant",
            form_id=form.id,
            promoted_donor_id=donor.id,
            lead_type="egg_donor",
        ),
    )
    _hold(db, test_org.id, "donor")
    with pytest.raises(PreservationDependencyError):
        form_service.delete_form(db, form)


def test_automatic_deletion_shares_staff_lock_and_skips_exclusive_lock(
    db, db_engine, test_user, test_org
):
    task = _task(db, test_org.id, test_user.id)
    with Session(db_engine) as other:
        lock_org_preservation(other, test_org.id)
        assert not can_delete_automatically(db, task)
    with Session(db_engine) as other:
        ensure_not_held(other, task)
        assert can_delete_automatically(db, task)


def test_released_foreign_and_unrelated_holds_allow_deletion(db, test_org, test_user):
    other = _save(db, Organization(name="Other", slug=f"other-{uuid4().hex}"))
    task = _task(db, test_org.id, test_user.id)
    task_id = task.id
    _hold(db, other.id, None)
    _hold(db, test_org.id, "task", task_id, released_at=datetime.now(UTC))
    _hold(db, test_org.id, "task", uuid4())
    _hold(db, test_org.id, "workflow_resume_job")
    task_service.delete_task(db, task)
    assert db.get(Task, task_id) is None


def test_follow_up_cleanup_keeps_held_task(db, test_org, test_user, surrogate):
    task = _task(db, test_org.id, test_user.id, surrogate_id=surrogate.id)
    surrogate.on_hold_follow_up_task_id = task.id
    _hold(db, test_org.id, None)
    assert surrogate_status_service._cleanup_on_hold_follow_up_task(db, surrogate=surrogate) is None
    db.flush()
    assert db.get(Task, task.id) is task
    assert surrogate.on_hold_follow_up_task_id is None


@pytest.mark.asyncio
async def test_google_sync_keeps_held_duplicate_and_remote_deletion(
    db, test_org, test_user, monkeypatch
):
    monkeypatch.setattr(google.oauth_service, "get_user_integration", lambda *_: object())
    monkeypatch.setattr(
        google.oauth_service, "get_access_token_async", AsyncMock(return_value="synthetic")
    )
    monkeypatch.setattr(
        google, "_list_google_task_lists", AsyncMock(return_value=([{"id": "list"}], None))
    )
    monkeypatch.setattr(
        google, "_list_google_tasks", AsyncMock(return_value=[{"id": "item", "deleted": True}])
    )
    tasks = [
        _task(db, test_org.id, test_user.id, google_task_id="item", google_task_list_id=key)
        for key in (google.GOOGLE_DEFAULT_TASKLIST_ID, "list")
    ]
    _hold(db, test_org.id, "task")
    await google._sync_google_tasks_for_user_async(db, user_id=test_user.id, org_id=test_org.id)
    for task in tasks:
        assert db.get(Task, task.id) is task
        assert task.google_task_id is None
