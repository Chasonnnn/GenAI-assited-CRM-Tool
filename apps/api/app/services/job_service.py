"""Job service - business logic for background job scheduling and processing."""

import logging
from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.enums import JobScope, JobStatus, JobType
from app.db.models import Job

logger = logging.getLogger(__name__)


class JobClaimLost(RuntimeError):
    """A stale worker tried to finish a job claimed by a newer generation."""


@dataclass(frozen=True, slots=True)
class StaleReconciliationRecovery:
    """Result of one bounded stale reconciliation-job sweep."""

    inspected: int
    requeued: int
    failed: int
    resolved: int


SPECIALIZED_RECOVERY_JOB_TYPES = frozenset(
    {
        JobType.ATTACHMENT_SCAN.value,
        JobType.FORM_SUBMISSION_FILE_SCAN.value,
        JobType.MESSAGE_MEDIA_SCAN.value,
        JobType.RESEND_EVENT_RECONCILE.value,
    }
)


def enqueue_job(
    db: Session,
    org_id: UUID,
    job_type: JobType,
    payload: dict,
    run_at: datetime | None = None,
    idempotency_key: str | None = None,
    commit: bool = True,
) -> Job:
    """
    Enqueue a new background job.

    If run_at is None, the job runs immediately.
    If idempotency_key is provided, a duplicate key fails with IntegrityError.
    Callers that expect duplicates use enqueue_job_if_absent instead.
    """
    job = Job(
        job_scope=JobScope.ORGANIZATION.value,
        organization_id=org_id,
        job_type=job_type.value,
        payload=payload,
        run_at=run_at or datetime.now(UTC),
        status=JobStatus.PENDING.value,
        idempotency_key=idempotency_key,
    )
    db.add(job)
    if commit:
        db.commit()
        db.refresh(job)
    else:
        db.flush()
    return job


def enqueue_job_if_absent(
    db: Session,
    org_id: UUID,
    job_type: JobType,
    payload: dict,
    *,
    idempotency_key: str,
    run_at: datetime | None = None,
    commit: bool = True,
) -> Job | None:
    """Enqueue an organization job unless a job with the same idempotency key exists.

    Uses INSERT ... ON CONFLICT DO NOTHING on the partial unique index
    uq_job_idempotency, so a duplicate raises no database error and needs no
    savepoint. Returns the new job, or None when the key already exists.
    The index is global, so a key held by another scope is reported as a warning
    and still creates nothing; keys must carry their own scope.
    """
    if not idempotency_key:
        raise ValueError("enqueue_job_if_absent requires an idempotency key")
    statement = (
        pg_insert(Job)
        .values(
            job_scope=JobScope.ORGANIZATION.value,
            organization_id=org_id,
            job_type=job_type.value,
            payload=payload,
            run_at=run_at or datetime.now(UTC),
            status=JobStatus.PENDING.value,
            idempotency_key=idempotency_key,
        )
        .on_conflict_do_nothing(
            index_elements=[Job.idempotency_key],
            index_where=Job.idempotency_key.is_not(None),
        )
        .returning(Job.id)
    )
    job_id = db.execute(statement).scalar_one_or_none()
    if job_id is None:
        holder_org_id = db.execute(
            select(Job.organization_id).where(Job.idempotency_key == idempotency_key)
        ).scalar_one_or_none()
        if holder_org_id is not None and holder_org_id != org_id:
            logger.warning(
                "Job idempotency key is held by another scope; nothing enqueued job_type=%s",
                job_type.value,
            )
        if commit:
            db.commit()
        return None
    if commit:
        db.commit()
    return db.get(Job, job_id)


def enqueue_platform_job(
    db: Session,
    job_type: JobType,
    payload: dict,
    run_at: datetime | None = None,
    idempotency_key: str | None = None,
    commit: bool = True,
) -> Job:
    """Enqueue a platform-owned job without inventing an organization."""
    job = Job(
        job_scope=JobScope.PLATFORM.value,
        organization_id=None,
        job_type=job_type.value,
        payload=payload,
        run_at=run_at or datetime.now(UTC),
        status=JobStatus.PENDING.value,
        idempotency_key=idempotency_key,
    )
    db.add(job)
    if commit:
        db.commit()
        db.refresh(job)
    else:
        db.flush()
    return job


def schedule_job(
    db: Session,
    org_id: UUID,
    job_type: JobType,
    payload: dict,
    run_at: datetime | None = None,
    idempotency_key: str | None = None,
) -> Job:
    """Schedule a new background job and commit it."""
    return enqueue_job(
        db=db,
        org_id=org_id,
        job_type=job_type,
        payload=payload,
        run_at=run_at,
        idempotency_key=idempotency_key,
        commit=True,
    )


def get_pending_jobs(db: Session, limit: int = 10) -> list[Job]:
    """
    Get pending jobs that are due to run.

    Returns jobs where status='pending' and run_at <= now, ordered by run_at.
    """
    now = datetime.now(UTC)
    return (
        db.query(Job)
        .filter(
            Job.status == JobStatus.PENDING.value,
            Job.run_at <= now,
        )
        .order_by(Job.run_at)
        .limit(limit)
        .all()
    )


def claim_pending_jobs(
    db: Session,
    limit: int = 10,
    job_types: list[JobType] | list[str] | None = None,
) -> list[Job]:
    """
    Atomically claim pending jobs by marking them running.

    Uses row locking on Postgres to avoid duplicate claims across workers.
    """
    now = datetime.now(UTC)
    type_values: list[str] | None = None
    if job_types is not None:
        type_values = [jt.value if isinstance(jt, JobType) else str(jt) for jt in job_types if jt]
        if not type_values:
            return []
    query = select(Job.id).where(
        Job.status == JobStatus.PENDING.value,
        Job.run_at <= now,
    )
    if type_values:
        query = query.where(Job.job_type.in_(type_values))
    query = query.order_by(Job.run_at, Job.id).limit(limit)
    if getattr(db.get_bind(), "dialect", None) and db.get_bind().dialect.name == "postgresql":
        query = query.with_for_update(skip_locked=True)

    claimed_ids = list(db.execute(query).scalars())
    if not claimed_ids:
        return []

    db.execute(
        update(Job)
        .where(Job.id.in_(claimed_ids))
        .values(
            status=JobStatus.RUNNING.value,
            attempts=Job.attempts + 1,
            claim_token=func.gen_random_uuid(),
            claimed_at=now,
        )
        .execution_options(synchronize_session=False)
    )

    db.commit()
    db.expire_all()

    claimed_jobs = db.query(Job).filter(Job.id.in_(claimed_ids)).all()
    claimed_by_id = {job.id: job for job in claimed_jobs}
    return [claimed_by_id[job_id] for job_id in claimed_ids if job_id in claimed_by_id]


def claim_job_for_dispatch(db: Session, job_id: UUID) -> Job | None:
    """Atomically transition a pending job to running for direct dispatch."""
    now = datetime.now(UTC)
    result = db.execute(
        update(Job)
        .where(
            Job.id == job_id,
            Job.status == JobStatus.PENDING.value,
            Job.run_at <= now,
        )
        .values(
            status=JobStatus.RUNNING.value,
            attempts=Job.attempts + 1,
            run_at=now,
            completed_at=None,
            last_error=None,
            claim_token=func.gen_random_uuid(),
            claimed_at=now,
        )
        .execution_options(synchronize_session=False)
    )
    if (result.rowcount or 0) != 1:
        db.expire_all()
        return None

    db.commit()
    db.expire_all()
    return db.query(Job).filter(Job.id == job_id).first()


def heartbeat_job_claim(
    db: Session,
    *,
    job_id: UUID,
    claim_token: UUID,
    heartbeat_at: datetime | None = None,
) -> bool:
    """Extend only the still-current running claim lease."""
    result = db.execute(
        update(Job)
        .where(
            Job.id == job_id,
            Job.status == JobStatus.RUNNING.value,
            Job.claim_token == claim_token,
        )
        .values(claimed_at=heartbeat_at or datetime.now(UTC))
        .execution_options(synchronize_session=False)
    )
    refreshed = (result.rowcount or 0) == 1
    db.commit()
    db.expire_all()
    return refreshed


def recover_stale_worker_claims(
    db: Session,
    *,
    stale_before: datetime,
    recovered_at: datetime,
    retry_safe_job_types: Collection[str],
    limit: int,
) -> dict[str, int]:
    """Recover stale tokened worker claims without replaying uncertain side effects."""
    safe_job_types = set(retry_safe_job_types) - SPECIALIZED_RECOVERY_JOB_TYPES
    query = (
        select(Job)
        .where(
            Job.status == JobStatus.RUNNING.value,
            Job.claim_token.is_not(None),
            Job.claimed_at.is_not(None),
            Job.claimed_at <= stale_before,
            Job.job_type.notin_(SPECIALIZED_RECOVERY_JOB_TYPES),
        )
        .order_by(Job.claimed_at, Job.id)
        .limit(max(1, limit))
    )
    if getattr(db.get_bind(), "dialect", None) and db.get_bind().dialect.name == "postgresql":
        query = query.with_for_update(skip_locked=True)

    candidates = list(db.execute(query).scalars())
    result_counts = {"requeued": 0, "quarantined": 0}
    email_notes = []
    for job in candidates:
        claim_token = job.claim_token
        claimed_at = job.claimed_at
        if claim_token is None or claimed_at is None:
            continue

        retry_safe = job.job_type in safe_job_types and job.attempts < job.max_attempts
        action = "requeued" if retry_safe else "quarantined"
        payload = dict(job.payload or {})
        payload["_claim_recovery"] = {
            "schema_version": 1,
            "non_replayable": not retry_safe,
            "reason_code": (
                "stale_claim_retry_safe" if retry_safe else "stale_claim_outcome_unknown"
            ),
            "recovered_at": recovered_at.isoformat(),
            "previous_claimed_at": claimed_at.isoformat(),
            "job_type": job.job_type,
        }
        values = {
            "status": JobStatus.PENDING.value if retry_safe else JobStatus.FAILED.value,
            "payload": payload,
            "last_error": (
                "Stale worker claim recovered for audited retry"
                if retry_safe
                else "Stale worker claim quarantined because the side-effect outcome is unknown"
            ),
            "run_at": recovered_at if retry_safe else job.run_at,
            "completed_at": None if retry_safe else recovered_at,
            "claim_token": None,
            "claimed_at": None,
        }
        updated = db.execute(
            update(Job)
            .where(
                Job.id == job.id,
                Job.status == JobStatus.RUNNING.value,
                Job.claim_token == claim_token,
                Job.claimed_at == claimed_at,
                Job.claimed_at <= stale_before,
            )
            .values(**values)
            .execution_options(synchronize_session=False)
        )
        if (updated.rowcount or 0) == 1:
            result_counts[action] += 1
            if not retry_safe and job.job_type == JobType.AI_SEND_EMAIL.value:
                from app.services import ai_email_service

                note_id = ai_email_service.finish_failed_job(db, job)
                if note_id:
                    email_notes.append((note_id, job.organization_id))

    db.commit()
    db.expire_all()
    for note_id, org_id in email_notes:
        from app.services import note_service

        note_service.dispatch_note_added(db, note_id=note_id, org_id=org_id)
    return result_counts


def recover_stale_running_job(
    db: Session,
    *,
    job: Job,
    stale_before: datetime,
    recovered_at: datetime,
    error: str,
    commit: bool = False,
) -> bool:
    """Atomically requeue a stale job without overwriting a newer claim."""
    expected_claim_token = job.claim_token
    if expected_claim_token is None:
        claim_filter = Job.claim_token.is_(None)
        stale_filter = Job.run_at <= stale_before
    else:
        claim_filter = Job.claim_token == expected_claim_token
        stale_filter = Job.claimed_at <= stale_before

    result = db.execute(
        update(Job)
        .where(
            Job.id == job.id,
            Job.status == JobStatus.RUNNING.value,
            claim_filter,
            stale_filter,
        )
        .values(
            status=JobStatus.PENDING.value,
            last_error=error,
            run_at=recovered_at,
            completed_at=None,
            claim_token=None,
            claimed_at=None,
        )
        .execution_options(synchronize_session=False)
    )
    recovered = (result.rowcount or 0) == 1
    if recovered:
        if commit:
            db.commit()
        else:
            db.flush()
    db.expire(job)
    return recovered


def get_job(db: Session, job_id: UUID, org_id: UUID | None = None) -> Job | None:
    """Get a job by ID, optionally scoped to org."""
    query = db.query(Job).filter(Job.id == job_id)
    if org_id is not None:
        query = query.filter(
            Job.job_scope == JobScope.ORGANIZATION.value,
            Job.organization_id == org_id,
        )
    return query.first()


def get_job_by_idempotency_key(db: Session, *, org_id: UUID, idempotency_key: str) -> Job | None:
    """Return a job by idempotency key within organization scope."""
    return (
        db.query(Job)
        .filter(
            Job.job_scope == JobScope.ORGANIZATION.value,
            Job.organization_id == org_id,
            Job.idempotency_key == idempotency_key,
        )
        .first()
    )


def list_jobs(
    db: Session,
    org_id: UUID,
    status: JobStatus | None = None,
    job_type: JobType | None = None,
    limit: int = 50,
) -> list[Job]:
    """List jobs for an organization with optional filters."""
    query = db.query(Job).filter(
        Job.job_scope == JobScope.ORGANIZATION.value,
        Job.organization_id == org_id,
    )
    if status:
        query = query.filter(Job.status == status.value)
    if job_type:
        query = query.filter(Job.job_type == job_type.value)
    return query.order_by(Job.created_at.desc()).limit(limit).all()


def list_dead_letter_jobs(
    db: Session,
    *,
    org_id: UUID,
    job_type: JobType | None = None,
    exclude_job_type: JobType | None = None,
    limit: int = 100,
) -> list[Job]:
    """List failed (dead-letter) jobs for an organization."""
    query = db.query(Job).filter(
        Job.job_scope == JobScope.ORGANIZATION.value,
        Job.organization_id == org_id,
        Job.status == JobStatus.FAILED.value,
    )
    if job_type:
        query = query.filter(Job.job_type == job_type.value)
    if exclude_job_type:
        query = query.filter(Job.job_type != exclude_job_type.value)
    return query.order_by(Job.created_at.desc()).limit(max(1, min(limit, 500))).all()


def mark_job_running(db: Session, job: Job) -> Job:
    """Mark a job as running (increment attempts)."""
    job.status = JobStatus.RUNNING.value
    job.attempts += 1
    job.claim_token = uuid4()
    job.claimed_at = datetime.now(UTC)
    db.commit()
    db.refresh(job)
    return job


def mark_job_completed(db: Session, job: Job) -> Job:
    """Mark a job as completed."""
    if job.claim_token is not None:
        return complete_claimed_job(
            db,
            job_id=job.id,
            claim_token=job.claim_token,
        )
    job.status = JobStatus.COMPLETED.value
    job.completed_at = datetime.now(UTC)
    job.last_error = None
    job.claim_token = None
    job.claimed_at = None
    db.commit()
    db.refresh(job)
    return job


def complete_claimed_job(
    db: Session,
    *,
    job_id: UUID,
    claim_token: UUID | None,
) -> Job:
    """Complete only the still-current worker claim."""
    completed_at = datetime.now(UTC)
    claim_filter = (
        Job.claim_token.is_(None) if claim_token is None else Job.claim_token == claim_token
    )
    result = db.execute(
        update(Job)
        .where(
            Job.id == job_id,
            Job.status == JobStatus.RUNNING.value,
            claim_filter,
        )
        .values(
            status=JobStatus.COMPLETED.value,
            completed_at=completed_at,
            last_error=None,
            claim_token=None,
            claimed_at=None,
        )
        .execution_options(synchronize_session=False)
    )
    if (result.rowcount or 0) != 1:
        db.expire_all()
        raise JobClaimLost("job claim is no longer current")
    db.commit()
    db.expire_all()
    return db.query(Job).filter(Job.id == job_id).one()


def mark_job_failed(db: Session, job: Job, error: str) -> Job:
    """
    Mark a job as failed.

    If attempts < max_attempts, reset to pending for retry.
    """
    if job.claim_token is not None:
        retry_run_at = job.run_at
        return fail_claimed_job(
            db,
            job_id=job.id,
            claim_token=job.claim_token,
            error=error,
            retry_run_at=retry_run_at,
        )

    job.last_error = error
    if job.attempts < job.max_attempts:
        job.status = JobStatus.PENDING.value
    else:
        job.status = JobStatus.FAILED.value
        if job.job_type == JobType.RESEND_EVENT_RECONCILE.value:
            from app.services import email_reconciliation_service

            email_reconciliation_service.mark_orphan_case_exhausted_for_job(
                db,
                job=job,
            )
    job.claim_token = None
    job.claimed_at = None
    note_id = None
    if job.status == JobStatus.FAILED.value and job.job_type == JobType.AI_SEND_EMAIL.value:
        from app.services import ai_email_service

        note_id = ai_email_service.finish_failed_job(db, job)
    db.commit()
    db.refresh(job)
    if note_id:
        from app.services import note_service

        note_service.dispatch_note_added(db, note_id=note_id, org_id=job.organization_id)
    return job


def fail_claimed_job(
    db: Session,
    *,
    job_id: UUID,
    claim_token: UUID | None,
    error: str,
    retry_run_at: datetime | None = None,
) -> Job:
    """Fail or requeue only the still-current worker claim."""
    claim_filter = (
        Job.claim_token.is_(None) if claim_token is None else Job.claim_token == claim_token
    )
    job = db.execute(
        select(Job)
        .where(
            Job.id == job_id,
            Job.status == JobStatus.RUNNING.value,
            claim_filter,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one_or_none()
    if job is None:
        db.expire_all()
        raise JobClaimLost("job claim is no longer current")

    job.last_error = error
    if job.attempts < job.max_attempts:
        job.status = JobStatus.PENDING.value
        if retry_run_at is not None:
            job.run_at = retry_run_at
    else:
        job.status = JobStatus.FAILED.value
        if job.job_type == JobType.RESEND_EVENT_RECONCILE.value:
            from app.services import email_reconciliation_service

            email_reconciliation_service.mark_orphan_case_exhausted_for_job(
                db,
                job=job,
            )
    job.claim_token = None
    job.claimed_at = None
    note_id = None
    if job.status == JobStatus.FAILED.value and job.job_type == JobType.AI_SEND_EMAIL.value:
        from app.services import ai_email_service

        note_id = ai_email_service.finish_failed_job(db, job)
    db.commit()
    db.refresh(job)
    if note_id:
        from app.services import note_service

        note_service.dispatch_note_added(db, note_id=note_id, org_id=job.organization_id)
    return job


def recover_stale_resend_reconciliation_jobs(
    db: Session,
    *,
    now: datetime | None = None,
    stale_after: timedelta = timedelta(minutes=5),
    limit: int = 100,
) -> StaleReconciliationRecovery:
    """Recover crashed Resend correlation workers without reviving stale claims."""
    evaluated_at = now or datetime.now(UTC)
    cutoff = evaluated_at - stale_after
    query = (
        select(Job)
        .where(
            Job.job_type == JobType.RESEND_EVENT_RECONCILE.value,
            Job.status == JobStatus.RUNNING.value,
            Job.claimed_at.is_not(None),
            Job.claimed_at <= cutoff,
        )
        .order_by(Job.claimed_at, Job.id)
        .limit(max(1, min(limit, 500)))
    )
    if getattr(db.get_bind(), "dialect", None) and db.get_bind().dialect.name == "postgresql":
        query = query.with_for_update(skip_locked=True)
    jobs = list(db.execute(query).scalars())

    from app.db.models import ResendWebhookEvent
    from app.services import email_reconciliation_service

    requeued = 0
    failed = 0
    resolved = 0
    for job in jobs:
        payload = job.payload if isinstance(job.payload, dict) else {}
        try:
            event_id = UUID(str(payload.get("event_id")))
        except TypeError, ValueError:
            event_id = None
        event = None
        if event_id is not None:
            event = (
                db.query(ResendWebhookEvent)
                .filter(
                    ResendWebhookEvent.organization_id == job.organization_id,
                    ResendWebhookEvent.id == event_id,
                )
                .one_or_none()
            )

        if event is not None and event.processed_at is not None:
            job.status = JobStatus.COMPLETED.value
            job.completed_at = evaluated_at
            job.last_error = None
            email_reconciliation_service.resolve_orphan_webhook_case(
                db,
                event=event,
            )
            resolved += 1
        elif job.attempts < job.max_attempts:
            job.status = JobStatus.PENDING.value
            job.run_at = evaluated_at
            job.last_error = "reconciliation_worker_claim_expired"
            email_reconciliation_service.mark_orphan_case_claim_expired(
                db,
                job=job,
            )
            requeued += 1
        else:
            job.status = JobStatus.FAILED.value
            job.last_error = "automatic_reconciliation_exhausted"
            email_reconciliation_service.mark_orphan_case_exhausted_for_job(
                db,
                job=job,
            )
            failed += 1
        job.claim_token = None
        job.claimed_at = None

    if jobs:
        db.commit()
    return StaleReconciliationRecovery(
        inspected=len(jobs),
        requeued=requeued,
        failed=failed,
        resolved=resolved,
    )


def replay_failed_job(
    db: Session,
    *,
    org_id: UUID,
    job_id: UUID,
    reason: str | None = None,
    commit: bool = True,
) -> Job:
    """Reset a failed job back to pending for replay."""
    job = (
        db.query(Job)
        .filter(
            Job.id == job_id,
            Job.job_scope == JobScope.ORGANIZATION.value,
            Job.organization_id == org_id,
        )
        .first()
    )
    if job is None:
        raise ValueError("Job not found")
    if job.status != JobStatus.FAILED.value:
        raise ValueError("Only failed jobs can be replayed")
    if job.job_type == JobType.DATA_PURGE.value:
        from app.services import compliance_service

        compliance_service.ensure_data_purge_enabled()

    now = datetime.now(UTC)
    payload = dict(job.payload or {})
    if (
        job.job_type == JobType.WORKFLOW_EMAIL.value
        and payload.get("email_template_snapshot") is None
    ):
        raise ValueError("Cannot replay workflow email: queued template snapshot is unavailable")
    reconciliation_meta = payload.get("_reconciliation")
    if isinstance(reconciliation_meta, dict) and reconciliation_meta.get("non_replayable") is True:
        raise ValueError("Cannot replay job with non-replayable reconciliation")
    claim_recovery_meta = payload.get("_claim_recovery")
    if isinstance(claim_recovery_meta, dict) and claim_recovery_meta.get("non_replayable") is True:
        raise ValueError("Cannot replay job with non-replayable claim recovery")
    replay_meta = payload.get("_replay")
    if not isinstance(replay_meta, dict):
        replay_meta = {}
    replay_count = int(replay_meta.get("count", 0) or 0) + 1
    payload["_replay"] = {
        "count": replay_count,
        "reason": reason,
        "replayed_at": now.isoformat(),
    }
    job.payload = payload

    job.status = JobStatus.PENDING.value
    job.run_at = now
    job.attempts = 0
    job.completed_at = None
    job.last_error = None
    job.claim_token = None
    job.claimed_at = None

    if commit:
        db.commit()
        db.refresh(job)
    else:
        db.flush()
    return job


def list_replayable_jobs(
    db: Session,
    *,
    org_id: UUID,
    job_type: JobType | None = None,
    limit: int = 100,
) -> list[Job]:
    """List the failed jobs that a replay with the same arguments resets."""
    if job_type == JobType.DATA_PURGE:
        from app.services import compliance_service

        compliance_service.ensure_data_purge_enabled()
    return list_dead_letter_jobs(
        db,
        org_id=org_id,
        job_type=job_type,
        exclude_job_type=None if settings.DATA_PURGE_ENABLED else JobType.DATA_PURGE,
        limit=limit,
    )


def replay_failed_jobs(
    db: Session,
    *,
    org_id: UUID,
    job_type: JobType | None = None,
    limit: int = 100,
    reason: str | None = None,
) -> list[Job]:
    """Replay a batch of failed jobs."""
    jobs = list_replayable_jobs(db, org_id=org_id, job_type=job_type, limit=limit)
    replayed: list[Job] = []
    for job in jobs:
        replayed.append(
            replay_failed_job(
                db,
                org_id=org_id,
                job_id=job.id,
                reason=reason,
                commit=False,
            )
        )
    db.commit()
    for job in replayed:
        db.refresh(job)
    return replayed
