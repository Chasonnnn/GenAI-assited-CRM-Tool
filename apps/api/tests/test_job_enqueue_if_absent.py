"""Conflict-tolerant job enqueue: duplicates insert nothing and raise no database error."""

from __future__ import annotations

import logging
import uuid
from contextlib import contextmanager

from sqlalchemy import event

from app.db.enums import JobType
from app.db.models import Job, Organization
from app.services import job_service


@contextmanager
def _database_errors(db):
    """Collect every error the database returns while the block runs."""
    engine = db.connection().engine
    errors: list[str] = []

    def _record(context):
        errors.append(type(context.original_exception).__name__)

    event.listen(engine, "handle_error", _record)
    try:
        yield errors
    finally:
        event.remove(engine, "handle_error", _record)


def _other_org(db) -> Organization:
    org = Organization(
        id=uuid.uuid4(),
        name="Other Organization",
        slug=f"other-org-{uuid.uuid4().hex[:8]}",
    )
    db.add(org)
    db.flush()
    return org


def test_enqueue_job_if_absent_skips_duplicate_without_database_error(db, test_org):
    key = f"test-if-absent:{uuid.uuid4()}"
    with _database_errors(db) as errors:
        first = job_service.enqueue_job_if_absent(
            db,
            org_id=test_org.id,
            job_type=JobType.GOOGLE_CALENDAR_SYNC,
            payload={"n": 1},
            idempotency_key=key,
        )
        second = job_service.enqueue_job_if_absent(
            db,
            org_id=test_org.id,
            job_type=JobType.GOOGLE_CALENDAR_SYNC,
            payload={"n": 2},
            idempotency_key=key,
            commit=False,
        )

    assert errors == []
    assert first is not None
    assert first.organization_id == test_org.id
    assert first.job_scope == "organization"
    assert first.status == "pending"
    assert second is None
    rows = db.query(Job).filter(Job.idempotency_key == key).all()
    assert [(row.id, row.payload) for row in rows] == [(first.id, {"n": 1})]


def test_enqueue_job_if_absent_keeps_each_org_on_its_own_job(db, test_org):
    other = _other_org(db)
    suffix = uuid.uuid4()
    created = {
        org_id: job_service.enqueue_job_if_absent(
            db,
            org_id=org_id,
            job_type=JobType.GOOGLE_CALENDAR_WATCH_REFRESH,
            payload={},
            idempotency_key=f"google-calendar-binding-watch:{org_id}:{suffix}:1",
        )
        for org_id in (test_org.id, other.id)
    }

    assert {org_id: job.organization_id for org_id, job in created.items()} == {
        test_org.id: test_org.id,
        other.id: other.id,
    }
    assert all(
        job_service.enqueue_job_if_absent(
            db,
            org_id=org_id,
            job_type=JobType.GOOGLE_CALENDAR_WATCH_REFRESH,
            payload={},
            idempotency_key=f"google-calendar-binding-watch:{org_id}:{suffix}:1",
        )
        is None
        for org_id in (test_org.id, other.id)
    )


def test_enqueue_job_if_absent_never_reuses_another_orgs_key(db, test_org, caplog):
    other = _other_org(db)
    key = f"test-if-absent-foreign:{uuid.uuid4()}"
    held = job_service.enqueue_job_if_absent(
        db,
        org_id=other.id,
        job_type=JobType.GOOGLE_TASKS_SYNC,
        payload={"owner": "other"},
        idempotency_key=key,
    )
    assert held is not None
    db.expunge(held)

    with caplog.at_level(logging.WARNING, logger="app.services.job_service"):
        result = job_service.enqueue_job_if_absent(
            db,
            org_id=test_org.id,
            job_type=JobType.GOOGLE_TASKS_SYNC,
            payload={"owner": "test"},
            idempotency_key=key,
        )

    assert result is None
    assert db.query(Job).filter(Job.organization_id == test_org.id).count() == 0
    stored = db.query(Job).filter(Job.idempotency_key == key).one()
    assert (stored.organization_id, stored.payload) == (other.id, {"owner": "other"})
    assert "held by another scope" in caplog.text
    assert key not in caplog.text
