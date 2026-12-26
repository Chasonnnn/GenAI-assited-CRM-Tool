"""List responses are serialized before their audit commit.

A commit expires every loaded row. Reading a row after it issues one SELECT per row.
"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import event

from app.core.encryption import hash_email
from app.db.models import (
    Appointment,
    Attachment,
    AuditLog,
    Donor,
    EntityNote,
    IntendedParent,
    Match,
    PipelineStage,
    Surrogate,
    Task,
)
from app.services import pipeline_service

ROWS = 3


def _stage(db, org_id, user_id, entity_type) -> PipelineStage:
    pipeline = pipeline_service.get_or_create_default_pipeline(
        db, org_id, user_id, entity_type=entity_type
    )
    return (
        db.query(PipelineStage)
        .filter(PipelineStage.pipeline_id == pipeline.id)
        .order_by(PipelineStage.order)
        .first()
    )


def _people(db, org, user, model, entity_type, **fields):
    stage = _stage(db, org.id, user.id, entity_type)
    rows = []
    for number in range(ROWS):
        email = f"reload-{uuid4().hex}@example.test"
        extra = {key: value(number, stage) for key, value in fields.items()}
        rows.append(
            model(
                organization_id=org.id,
                full_name=f"Reload {number}",
                email=email,
                email_hash=hash_email(email),
                stage_id=stage.id,
                owner_type="user",
                owner_id=user.id,
                **extra,
            )
        )
    db.add_all(rows)
    db.flush()
    return rows


def _surrogates(db, org, user):
    return _people(
        db,
        org,
        user,
        Surrogate,
        "surrogate",
        surrogate_number=lambda n, _: f"S{20001 + n}",
        status_label=lambda _, stage: stage.label,
        created_by_user_id=lambda *_: user.id,
    )


def _intended_parents(db, org, user):
    return _people(
        db,
        org,
        user,
        IntendedParent,
        "intended_parent",
        intended_parent_number=lambda n, _: f"I{20001 + n}",
        status=lambda _, stage: stage.slug,
    )


def _notes(db, org, user, entity_type, entity_id):
    db.add_all(
        EntityNote(
            organization_id=org.id,
            entity_type=entity_type,
            entity_id=entity_id,
            author_id=user.id,
            content=f"<p>Note {number}</p>",
        )
        for number in range(ROWS)
    )


def _seed(db, org, user, case) -> str:
    if case == "surrogates":
        _surrogates(db, org, user)
        return "/surrogates"
    if case == "surrogate_notes":
        surrogate = _surrogates(db, org, user)[0]
        _notes(db, org, user, "surrogate", surrogate.id)
        return f"/surrogates/{surrogate.id}/notes"
    if case == "intended_parents":
        _intended_parents(db, org, user)
        return "/intended-parents"
    if case == "intended_parent_notes":
        parent = _intended_parents(db, org, user)[0]
        _notes(db, org, user, "intended_parent", parent.id)
        return f"/intended-parents/{parent.id}/notes"
    if case == "donors":
        _people(
            db,
            org,
            user,
            Donor,
            "egg_donor",
            donor_number=lambda n, _: f"D{20001 + n}",
            donor_type=lambda *_: "egg",
        )
        return "/donors"
    if case == "tasks":
        db.add_all(
            Task(
                organization_id=org.id,
                title=f"Task {number}",
                task_type="other",
                owner_type="user",
                owner_id=user.id,
                created_by_user_id=user.id,
            )
            for number in range(ROWS)
        )
        return "/tasks"
    if case == "appointments":
        start = datetime.now(UTC) + timedelta(days=1)
        db.add_all(
            Appointment(
                organization_id=org.id,
                user_id=user.id,
                client_name=f"Client {number}",
                client_email=f"client-{number}@example.test",
                client_phone="+15550000000",
                client_timezone="America/New_York",
                scheduled_start=start + timedelta(hours=number),
                scheduled_end=start + timedelta(hours=number, minutes=30),
                duration_minutes=30,
                meeting_mode="phone",
                status="confirmed",
            )
            for number in range(ROWS)
        )
        return "/appointments"
    surrogate = _surrogates(db, org, user)[0]
    parent = _intended_parents(db, org, user)[0]
    match = Match(
        organization_id=org.id,
        match_number="M20001",
        surrogate_id=surrogate.id,
        intended_parent_id=parent.id,
        status="accepted",
    )
    db.add(match)
    _notes(db, org, user, "surrogate", surrogate.id)
    db.add_all(
        Attachment(
            organization_id=org.id,
            surrogate_id=surrogate.id,
            uploaded_by_user_id=user.id,
            filename=f"file-{number}.txt",
            storage_key=f"test/reload-{number}",
            content_type="text/plain",
            file_size=1,
            checksum_sha256=str(number) * 64,
            scan_status="clean",
        )
        for number in range(ROWS)
    )
    db.flush()
    return f"/matches/{match.id}/work"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("case", "tables", "audit_target"),
    [
        ("surrogates", ("surrogates",), "surrogate_list"),
        ("surrogate_notes", ("entity_notes",), "surrogate"),
        ("intended_parents", ("intended_parents",), "intended_parent_list"),
        ("intended_parent_notes", ("entity_notes",), "intended_parent"),
        ("donors", ("donors",), "donor_list"),
        ("tasks", ("tasks",), "task_list"),
        ("appointments", ("appointments",), "appointment_list"),
        ("match_work", ("entity_notes", "attachments", "matches"), "task_list"),
    ],
)
async def test_list_does_not_reload_rows_after_audit_commit(
    db, authed_client, test_org, test_user, case, tables, audit_target
):
    url = _seed(db, test_org, test_user, case)
    db.commit()
    statements = []

    def record(_conn, _cursor, statement, *_args):
        statements.append(" ".join(statement.split()))

    bind = db.get_bind()
    event.listen(bind, "before_cursor_execute", record)
    try:
        response = await authed_client.get(url)
    finally:
        event.remove(bind, "before_cursor_execute", record)

    assert response.status_code == 200, response.text
    body = response.json()
    rows = body if isinstance(body, list) else body.get("items", body.get("notes"))
    assert len(rows) == ROWS
    if case == "match_work":
        assert len(body["files"]) == ROWS
    for table in tables:
        assert [s for s in statements if f"WHERE {table}.id = %(pk_1)s" in s] == []
    assert (
        db.query(AuditLog)
        .filter(
            AuditLog.organization_id == test_org.id,
            AuditLog.event_type == "phi_viewed",
            AuditLog.target_type == audit_target,
        )
        .count()
        == 1
    )
