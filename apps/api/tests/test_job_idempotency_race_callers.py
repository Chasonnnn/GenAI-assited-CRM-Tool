"""Keyed job enqueues that lose a race to another writer skip the job without a database error.

Each caller below checks for an existing job first. Two writers can both pass that check;
the second insert then meets uq_job_idempotency. Before ON CONFLICT DO NOTHING, Postgres
logged an ERROR for each such insert. These tests bypass the pre-check to force the race.
"""

from __future__ import annotations

import contextlib
import logging
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event


@contextlib.contextmanager
def database_errors(db):
    engine = db.connection().engine
    errors: list[str] = []

    def record(context):
        # Only the job key matters here; the skip path's monitor row is written on its own
        # connection, which cannot see this test's uncommitted outer transaction.
        if "uq_job_idempotency" in str(context.original_exception):
            errors.append(type(context.original_exception).__name__)

    event.listen(engine, "handle_error", record)
    try:
        yield errors
    finally:
        event.remove(engine, "handle_error", record)


def _skip_pre_check(monkeypatch):
    from app.services import job_service

    monkeypatch.setattr(job_service, "get_job_by_idempotency_key", lambda *_a, **_k: None)


def _setup_sweep(db, test_org, test_user, monkeypatch, now):
    from app import worker
    from app.db.models import AutomationWorkflow

    db.add(
        AutomationWorkflow(
            organization_id=test_org.id,
            name="Every minute schedule",
            trigger_type="scheduled",
            trigger_config={"cron": "* * * * *", "timezone": "UTC"},
            actions=[],
            is_enabled=True,
        )
    )
    db.commit()
    monkeypatch.setattr(worker, "WORKFLOW_SWEEP_FALLBACK_ENABLED", True)
    return worker.maybe_schedule_workflow_sweep_jobs, "Workflow sweep fallback"


def _setup_maintenance(db, test_org, test_user, monkeypatch, now):
    from app import worker
    from app.db.models import AutomationWorkflow

    db.add(
        AutomationWorkflow(
            organization_id=test_org.id,
            name="Inactivity workflow",
            trigger_type="inactivity",
            trigger_config={},
            actions=[],
            is_enabled=True,
        )
    )
    db.commit()
    monkeypatch.setattr(worker, "WORKFLOW_MAINTENANCE_FALLBACK_ENABLED", True)
    return worker.maybe_schedule_workflow_maintenance_jobs, "Workflow maintenance fallback"


def _setup_approval_expiry(db, test_org, test_user, monkeypatch, now):
    from app import worker
    from app.db.enums import OwnerType, TaskStatus, TaskType
    from app.db.models import Task

    db.add(
        Task(
            organization_id=test_org.id,
            created_by_user_id=test_user.id,
            owner_type=OwnerType.USER.value,
            owner_id=test_user.id,
            title="Approve workflow",
            task_type=TaskType.WORKFLOW_APPROVAL.value,
            status=TaskStatus.PENDING.value,
            due_at=now - timedelta(minutes=1),
        )
    )
    db.commit()
    monkeypatch.setattr(worker, "WORKFLOW_APPROVAL_EXPIRY_FALLBACK_ENABLED", True)
    return worker.maybe_schedule_workflow_approval_expiry_jobs, "Workflow approval expiry fallback"


@pytest.mark.parametrize("setup", [_setup_sweep, _setup_maintenance, _setup_approval_expiry])
def test_worker_fallback_counts_a_lost_race_as_duplicate(
    db, test_org, test_user, monkeypatch, caplog, setup
):
    from app.db.models import Job
    from app.services import org_service

    now = datetime(2026, 7, 26, 9, 1, 37, tzinfo=UTC)
    monkeypatch.setattr(org_service, "list_orgs", lambda _db: [test_org])
    schedule, message = setup(db, test_org, test_user, monkeypatch, now)
    caplog.set_level(logging.INFO, logger="app.worker")

    schedule(db, now=now, last_run_at=None)
    jobs_before = db.query(Job).filter(Job.organization_id == test_org.id).count()
    _skip_pre_check(monkeypatch)
    caplog.clear()
    with database_errors(db) as errors:
        schedule(db, now=now, last_run_at=None)

    assert errors == []
    assert db.query(Job).filter(Job.organization_id == test_org.id).count() == jobs_before
    [line] = [r.getMessage() for r in caplog.records if r.getMessage().startswith(message)]
    assert "jobs=0 duplicates=1" in line


def _dataset_settings(db, org_id):
    from app.services import meta_crm_dataset_settings_service

    settings = meta_crm_dataset_settings_service.get_or_create_settings(db, org_id)
    settings.dataset_id = "1428122951556949"
    settings.access_token_encrypted = meta_crm_dataset_settings_service.encrypt_access_token(
        "meta-token"
    )
    settings.enabled = True
    settings.send_hashed_pii = True
    settings.event_mapping = [
        {
            "stage_key": "pre_qualified",
            "event_name": "Qualified",
            "bucket": "qualified",
            "enabled": True,
        }
    ]
    db.commit()
    return settings


def test_website_dataset_event_lost_race_is_a_duplicate_skip(db, test_org, monkeypatch):
    from app.db.enums import JobType
    from app.db.models import Job
    from app.services import meta_crm_dataset_service
    from tests.test_meta_crm_dataset_outbound import _create_form_submission_for_meta_event

    _dataset_settings(db, test_org.id)
    submission_id = _create_form_submission_for_meta_event(db, test_org.id)
    kwargs = dict(
        organization_id=test_org.id,
        submission_id=submission_id,
        intake_lead_id=None,
        event_source_url="https://example.test",
        attribution={"fbc": "fb.1.1772942400.race-click"},
        email="lead@example.com",
        phone=None,
    )
    assert meta_crm_dataset_service.enqueue_website_lead_event(db, **kwargs)["queued"] is True
    _skip_pre_check(monkeypatch)

    with database_errors(db) as errors:
        result = meta_crm_dataset_service.enqueue_website_lead_event(db, **kwargs)

    assert errors == []
    assert (result["queued"], result["reason"]) == (False, "duplicate")
    assert (
        db.query(Job)
        .filter(
            Job.organization_id == test_org.id,
            Job.job_type == JobType.META_CRM_DATASET_EVENT.value,
        )
        .count()
        == 1
    )


def test_stage_dataset_event_lost_race_is_a_duplicate_skip(db, test_org, test_user, monkeypatch):
    from app.db.enums import JobType, SurrogateSource
    from app.db.models import Job, MetaLead
    from app.schemas.surrogate import SurrogateCreate
    from app.services import meta_crm_dataset_service, surrogate_service

    meta_lead = MetaLead(
        organization_id=test_org.id,
        meta_lead_id=f"lead-{uuid.uuid4().hex[:8]}",
        meta_form_id="form_1",
        meta_page_id="page_1",
        field_data={},
        field_data_raw={},
        received_at=datetime.now(UTC),
    )
    db.add(meta_lead)
    db.commit()
    surrogate = surrogate_service.create_surrogate(
        db,
        test_org.id,
        test_user.id,
        SurrogateCreate(
            full_name="Race Lead", email="race@example.com", source=SurrogateSource.META
        ),
    )
    surrogate.meta_lead_id = meta_lead.id
    _dataset_settings(db, test_org.id)
    kwargs = dict(
        stage_key="pre_qualified", stage_slug="pre_qualified", stage_label="Pre Qualified"
    )
    assert meta_crm_dataset_service.enqueue_stage_event(db, surrogate, **kwargs)["queued"] is True
    _skip_pre_check(monkeypatch)

    with database_errors(db) as errors:
        result = meta_crm_dataset_service.enqueue_stage_event(db, surrogate, **kwargs)

    assert errors == []
    assert (result["queued"], result["reason"]) == (False, "duplicate")
    assert (
        db.query(Job)
        .filter(
            Job.organization_id == test_org.id,
            Job.job_type == JobType.META_CRM_DATASET_EVENT.value,
        )
        .count()
        == 1
    )


def test_google_task_cleanup_lost_race_returns_the_winning_job(
    db, test_org, test_user, monkeypatch
):
    from app.db.enums import JobType
    from app.services import google_tasks_cleanup_service, job_service

    real_enqueue = job_service.enqueue_job_if_absent
    winner: dict[str, object] = {}

    def racing_enqueue(db_, *args, **kwargs):
        # Another writer inserts the same tombstone after the pre-check.
        winner["job"] = job_service.enqueue_job(
            db=db_,
            org_id=kwargs["org_id"],
            job_type=JobType.GOOGLE_TASK_REMOTE_DELETE,
            payload=kwargs["payload"],
            idempotency_key=kwargs["idempotency_key"],
            commit=False,
        )
        return real_enqueue(db_, *args, **kwargs)

    monkeypatch.setattr(job_service, "enqueue_job_if_absent", racing_enqueue)

    with database_errors(db) as errors:
        job = google_tasks_cleanup_service.enqueue_remote_deletion(
            db,
            org_id=test_org.id,
            user_id=test_user.id,
            source_task_id=uuid.uuid4(),
            google_task_id="remote-task-1",
            google_task_list_id="list-1",
        )

    assert errors == []
    assert job.id == winner["job"].id
    assert job.organization_id == test_org.id
