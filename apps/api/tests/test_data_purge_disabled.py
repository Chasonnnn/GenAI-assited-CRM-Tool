"""With DATA_PURGE_ENABLED off, no entry path deletes an expired record."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app import worker
from app.core.config import Settings, settings
from app.db.enums import JobStatus, JobType, Role
from app.db.models import DataRetentionPolicy, Job, Task
from app.db.session import SessionLocal
from app.routers import internal as internal_router
from app.services import (
    alert_service,
    compliance_service,
    interview_service,
    job_service,
    org_service,
)


class _SessionCtx:
    def __init__(self, db):
        self._db = db

    def __enter__(self):
        return self._db

    def __exit__(self, exc_type, exc, tb):
        return False


@pytest.fixture(autouse=True)
def _purge_disabled(request, monkeypatch):
    """Keep a developer's environment from turning the purge on in these tests."""
    if request.node.name != "test_data_purge_is_off_by_default":
        monkeypatch.setattr(settings, "DATA_PURGE_ENABLED", False)


@pytest.fixture
def db(db_engine):
    """A session whose rollbacks stay inside the test transaction, as the worker expects."""
    connection = db_engine.connect()
    outer_transaction = connection.begin()
    session = SessionLocal(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        outer_transaction.rollback()
        connection.close()


@pytest.fixture
def expired_task(db, test_org, test_user):
    task = Task(
        organization_id=test_org.id,
        created_by_user_id=test_user.id,
        owner_type="user",
        owner_id=test_user.id,
        title="Review",
        is_completed=True,
        completed_at=datetime.now(UTC) - timedelta(days=30),
    )
    policy = DataRetentionPolicy(
        organization_id=test_org.id, entity_type="tasks", retention_days=1, is_active=True
    )
    db.add_all([task, policy])
    db.commit()
    return task.id


@pytest.fixture
def run_worker(db, monkeypatch):
    """Run the worker loop once, for purge jobs only, on the test session."""
    monkeypatch.setattr(worker, "SessionLocal", lambda: _SessionCtx(db))
    monkeypatch.setattr(worker, "WORKER_JOB_TYPES", [JobType.DATA_PURGE.value])
    monkeypatch.setattr(worker, "WORKER_CUTOVER_HOLD", False)
    monkeypatch.setattr(worker, "BATCH_SIZE", 10)
    for schedule in ("maybe_schedule_google_calendar_sync_jobs", "maybe_schedule_gmail_sync_jobs"):
        monkeypatch.setattr(worker, schedule, lambda *a, **k: datetime.now(UTC))
    monkeypatch.setattr(
        worker.job_service,
        "recover_stale_resend_reconciliation_jobs",
        lambda *a, **k: SimpleNamespace(inspected=0, requeued=0, failed=0, resolved=0),
    )
    monkeypatch.setattr(worker, "_start_claim_heartbeat", lambda **_kwargs: None)
    monkeypatch.setattr(alert_service, "record_alert_isolated", lambda **_kwargs: None)

    async def stop(_seconds):
        raise RuntimeError("stop-loop")

    monkeypatch.setattr(worker.asyncio, "sleep", stop)

    async def run():
        with pytest.raises(RuntimeError, match="stop-loop"):
            await worker.worker_loop()

    return run


def _purge_jobs(db, org_id):
    return db.query(Job).filter_by(organization_id=org_id, job_type=JobType.DATA_PURGE.value)


def test_data_purge_is_off_by_default():
    assert Settings.model_fields["DATA_PURGE_ENABLED"].default is False


@pytest.mark.asyncio
async def test_settings_page_purge_is_refused(
    db, authed_client, test_auth, test_org, expired_task, run_worker
):
    response = await authed_client.post("/compliance/purge-execute", json={})
    await run_worker()

    assert db.query(Task).filter_by(id=expired_task).count() == 1
    assert response.status_code == 409
    assert "DATA_PURGE_ENABLED" in response.json()["detail"]
    assert _purge_jobs(db, test_org.id).count() == 0


@pytest.mark.asyncio
async def test_internal_endpoint_purge_is_refused(
    db, client, monkeypatch, test_org, expired_task, run_worker
):
    monkeypatch.setattr(internal_router, "verify_internal_secret", lambda _provided: None)
    monkeypatch.setattr(internal_router, "SessionLocal", lambda: _SessionCtx(db))

    response = await client.post(
        "/internal/scheduled/data-purge", headers={"X-Internal-Secret": "synthetic"}
    )
    await run_worker()

    assert db.query(Task).filter_by(id=expired_task).count() == 1
    assert response.status_code == 409
    assert _purge_jobs(db, test_org.id).count() == 0


@pytest.mark.asyncio
async def test_queued_purge_job_fails_with_the_reason(
    db, test_org, test_user, expired_task, run_worker, caplog
):
    job = job_service.schedule_job(
        db=db,
        org_id=test_org.id,
        job_type=JobType.DATA_PURGE,
        payload={"org_id": str(test_org.id), "user_id": str(test_user.id)},
    )

    with caplog.at_level("INFO"):
        await run_worker()

    assert db.query(Task).filter_by(id=expired_task).count() == 1
    db.refresh(job)
    assert job.status == JobStatus.FAILED.value
    assert job.last_error == "Data purge is disabled (DATA_PURGE_ENABLED); nothing deleted"
    logged = [record.getMessage() for record in caplog.records if record.levelname == "ERROR"]
    assert any(str(job.id) in line and "DataPurgeDisabledError" in line for line in logged)


def _failed_job(db, org_id, job_type):
    job = job_service.schedule_job(
        db=db, org_id=org_id, job_type=job_type, payload={"org_id": str(org_id)}
    )
    job.status = JobStatus.FAILED.value
    job.last_error = "Synthetic failure"
    db.commit()
    return job


@pytest.mark.asyncio
async def test_failed_purge_job_cannot_be_replayed(db, authed_client, test_org):
    other = _failed_job(db, test_org.id, JobType.NOTIFICATION)
    purge = _failed_job(db, test_org.id, JobType.DATA_PURGE)
    other.created_at = purge.created_at - timedelta(hours=1)
    db.commit()

    single = await authed_client.post(f"/jobs/{purge.id}/replay", json={})
    purge_only = await authed_client.post("/jobs/dlq/replay", json={"job_type": "data_purge"})
    # The newer purge job must not use up the batch limit.
    bulk = await authed_client.post("/jobs/dlq/replay", json={"limit": 1})

    db.refresh(purge)
    assert purge.status == JobStatus.FAILED.value
    assert purge.last_error == "Synthetic failure"
    assert single.status_code == 422
    assert "DATA_PURGE_ENABLED" in single.json()["detail"]
    assert purge_only.status_code == 422
    assert bulk.json()["job_ids"] == [str(other.id)]


def test_replay_cli_previews_the_jobs_that_it_replays(db, test_org, monkeypatch):
    from click.testing import CliRunner

    from app import cli

    other = _failed_job(db, test_org.id, JobType.NOTIFICATION)
    purge = _failed_job(db, test_org.id, JobType.DATA_PURGE)
    other.created_at = purge.created_at - timedelta(hours=1)
    db.commit()
    other_id, purge_id = str(other.id), str(purge.id)
    monkeypatch.setattr(cli, "SessionLocal", lambda: db)
    monkeypatch.setattr(db, "close", lambda: None)
    arguments = ["replay-failed-jobs", "--org-id", str(test_org.id), "--limit", "1"]

    preview = CliRunner().invoke(cli.cli, [*arguments, "--dry-run"])
    assert other_id in preview.output
    assert purge_id not in preview.output
    CliRunner().invoke(cli.cli, arguments)

    db.expire_all()
    assert db.get(Job, purge.id).status == JobStatus.FAILED.value
    assert db.get(Job, other.id).status == JobStatus.PENDING.value


@pytest.mark.asyncio
async def test_retention_policy_cannot_be_activated(db, authed_client, test_org):
    body = {"entity_type": "tasks", "retention_days": 30}
    active = await authed_client.post("/compliance/policies", json={**body, "is_active": True})
    policies = compliance_service.list_retention_policies(db, test_org.id)
    inactive = await authed_client.post("/compliance/policies", json={**body, "is_active": False})

    assert [policy for policy in policies if policy.is_active] == []
    assert active.status_code == 400
    assert inactive.status_code == 200
    assert inactive.json()["is_active"] is False


def test_interview_gets_no_expiry_from_an_active_policy(db, test_org):
    db.add(
        DataRetentionPolicy(
            organization_id=test_org.id, entity_type="interview", retention_days=30, is_active=True
        )
    )
    db.flush()
    assert interview_service._get_retention_policy(db, test_org.id) is None


def test_direct_purge_call_is_refused(db, test_org, test_user, expired_task):
    with pytest.raises(compliance_service.DataPurgeDisabledError):
        compliance_service.execute_purge(db, test_org.id, test_user.id)
    assert db.query(Task).filter_by(id=expired_task).count() == 1


def test_new_organization_has_no_active_retention_policy(db):
    org = org_service.create_org(db, name="New agency", slug=f"new-{uuid4().hex[:8]}")

    policies = compliance_service.list_retention_policies(db, org.id)
    assert len(policies) == 22
    assert [policy.entity_type for policy in policies if policy.is_active] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("enabled", [False, True])
async def test_purge_status_reports_the_setting(authed_client, monkeypatch, enabled):
    monkeypatch.setattr(settings, "DATA_PURGE_ENABLED", enabled)
    response = await authed_client.get("/compliance/purge-status")
    assert response.status_code == 200
    assert response.json() == {"enabled": enabled}


@pytest.mark.asyncio
async def test_purge_status_needs_the_compliance_permission(db, authed_client, test_auth):
    from app.db.models import Membership

    db.query(Membership).filter_by(user_id=test_auth.user.id).update(
        {"role": Role.INTAKE_SPECIALIST.value}
    )
    db.commit()
    response = await authed_client.get("/compliance/purge-status")
    assert response.status_code == 403
