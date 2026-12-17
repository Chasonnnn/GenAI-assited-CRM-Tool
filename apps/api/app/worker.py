"""
Background worker for processing scheduled jobs.

Usage:
    python -m app.worker

The worker polls for pending jobs and processes them.
For production, run this as a separate process (e.g., systemd service, Docker container).
"""

import asyncio
import logging
import os
import secrets
import sys
import threading
from datetime import UTC, datetime, timedelta
from uuid import UUID

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings
from app.core.gcp_monitoring import report_exception, setup_gcp_monitoring
from app.core.safe_errors import exception_summary, safe_error_text
from app.core.structured_logging import build_log_context
from app.db.enums import JobStatus, JobType
from app.db.models import EmailLog
from app.db.session import SessionLocal
from app.jobs.handlers.ai import process_ai_chat  # noqa: F401
from app.jobs.handlers.email import process_workflow_email  # noqa: F401
from app.jobs.handlers.exports import process_admin_export  # noqa: F401
from app.jobs.handlers.imports import process_csv_import  # noqa: F401
from app.jobs.handlers.interviews import process_interview_transcription  # noqa: F401
from app.jobs.handlers.meta import (  # noqa: F401
    process_meta_form_sync,
    process_meta_hierarchy_sync,
    process_meta_lead_fetch,
    process_meta_spend_sync,
)
from app.jobs.registry import resolve_job_handler
from app.services import (
    email_delivery_dispatch,
    email_service,
    job_service,
    messaging_delivery_service,
    messaging_dispatch_service,
    scan_claim_recovery_service,
    scan_dispatch_service,
)

monitoring = setup_gcp_monitoring(settings.GCP_SERVICE_NAME)

# Configure logging (fallback when Cloud Logging isn't enabled)
if not monitoring.logging_enabled:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
logger = logging.getLogger(__name__)

# Worker configuration
POLL_INTERVAL_SECONDS = int(os.getenv("WORKER_POLL_INTERVAL", "10"))
BATCH_SIZE = int(os.getenv("WORKER_BATCH_SIZE", "10"))
SESSION_CLEANUP_INTERVAL_SECONDS = int(os.getenv("SESSION_CLEANUP_INTERVAL_SECONDS", "3600"))


def _env_flag_enabled(raw: str | None, *, default: bool = True) -> bool:
    if raw is None:
        return default
    token = raw.strip().lower()
    if not token:
        return default
    return token not in {"0", "false", "no", "off"}


GOOGLE_CALENDAR_SYNC_FALLBACK_ENABLED = _env_flag_enabled(
    os.getenv("GOOGLE_CALENDAR_SYNC_FALLBACK_ENABLED"),
    default=True,
)
GOOGLE_CALENDAR_SYNC_FALLBACK_INTERVAL_SECONDS = int(
    os.getenv("GOOGLE_CALENDAR_SYNC_FALLBACK_INTERVAL_SECONDS", "300")
)
GMAIL_SYNC_FALLBACK_ENABLED = _env_flag_enabled(
    os.getenv("GMAIL_SYNC_FALLBACK_ENABLED"),
    default=True,
)
GMAIL_SYNC_FALLBACK_INTERVAL_SECONDS = int(os.getenv("GMAIL_SYNC_FALLBACK_INTERVAL_SECONDS", "60"))
WORKFLOW_SWEEP_FALLBACK_ENABLED = _env_flag_enabled(
    os.getenv("WORKFLOW_SWEEP_FALLBACK_ENABLED"),
    default=True,
)
WORKFLOW_SWEEP_FALLBACK_INTERVAL_SECONDS = int(
    os.getenv("WORKFLOW_SWEEP_FALLBACK_INTERVAL_SECONDS", "60")
)
TWILIO_READINESS_REFRESH_ENABLED = _env_flag_enabled(
    os.getenv("TWILIO_READINESS_REFRESH_ENABLED"),
    default=True,
)
TWILIO_READINESS_REFRESH_INTERVAL_SECONDS = int(
    os.getenv("TWILIO_READINESS_REFRESH_INTERVAL_SECONDS", "900")
)
TWILIO_READINESS_REFRESH_BATCH_SIZE = int(os.getenv("TWILIO_READINESS_REFRESH_BATCH_SIZE", "20"))
WORKFLOW_MAINTENANCE_FALLBACK_ENABLED = _env_flag_enabled(
    os.getenv("WORKFLOW_MAINTENANCE_FALLBACK_ENABLED"),
    default=False,
)
WORKFLOW_MAINTENANCE_FALLBACK_INTERVAL_SECONDS = int(
    os.getenv("WORKFLOW_MAINTENANCE_FALLBACK_INTERVAL_SECONDS", "3600")
)
NOTIFICATION_DIGEST_ENABLED = _env_flag_enabled(os.getenv("NOTIFICATION_DIGEST_ENABLED"))
NOTIFICATION_DIGEST_INTERVAL_SECONDS = int(os.getenv("NOTIFICATION_DIGEST_INTERVAL_SECONDS", "900"))
WORKFLOW_APPROVAL_EXPIRY_FALLBACK_ENABLED = _env_flag_enabled(
    os.getenv("WORKFLOW_APPROVAL_EXPIRY_FALLBACK_ENABLED"),
    default=False,
)
WORKFLOW_APPROVAL_EXPIRY_FALLBACK_INTERVAL_SECONDS = int(
    os.getenv("WORKFLOW_APPROVAL_EXPIRY_FALLBACK_INTERVAL_SECONDS", "300")
)
EMAIL_DELIVERY_DISPATCH_ENABLED = _env_flag_enabled(
    os.getenv("EMAIL_DELIVERY_DISPATCH_ENABLED"),
    default=True,
)
EMAIL_DELIVERY_BATCH_SIZE = max(
    1,
    min(
        email_delivery_dispatch.MAX_DELIVERY_BATCH_SIZE,
        int(os.getenv("EMAIL_DELIVERY_BATCH_SIZE", "10")),
    ),
)
EMAIL_DELIVERY_MAX_BATCHES_PER_TICK = max(
    1,
    min(100, int(os.getenv("EMAIL_DELIVERY_MAX_BATCHES_PER_TICK", "10"))),
)
EMAIL_DELIVERY_LEASE_SECONDS = max(
    email_delivery_dispatch.MIN_DELIVERY_LEASE_SECONDS,
    int(os.getenv("EMAIL_DELIVERY_LEASE_SECONDS", "120")),
)
MESSAGING_DELIVERY_DISPATCH_ENABLED = _env_flag_enabled(
    os.getenv("MESSAGING_DELIVERY_DISPATCH_ENABLED"),
    default=False,
)
MESSAGING_DELIVERY_BATCH_SIZE = max(
    1,
    min(
        messaging_dispatch_service.MAX_DISPATCH_BATCH_SIZE,
        int(os.getenv("MESSAGING_DELIVERY_BATCH_SIZE", "10")),
    ),
)
MESSAGING_DELIVERY_MAX_BATCHES_PER_TICK = max(
    1,
    min(100, int(os.getenv("MESSAGING_DELIVERY_MAX_BATCHES_PER_TICK", "10"))),
)
MESSAGING_DELIVERY_LEASE_SECONDS = max(
    30,
    int(os.getenv("MESSAGING_DELIVERY_LEASE_SECONDS", "120")),
)
WORKER_CUTOVER_HOLD = _env_flag_enabled(
    os.getenv("WORKER_CUTOVER_HOLD"),
    default=False,
)
WORKER_CLAIM_LEASE_SECONDS = int(os.getenv("WORKER_CLAIM_LEASE_SECONDS", "900"))
WORKER_CLAIM_HEARTBEAT_INTERVAL_SECONDS = int(
    os.getenv("WORKER_CLAIM_HEARTBEAT_INTERVAL_SECONDS", "30")
)
WORKER_STALE_CLAIM_REAPER_INTERVAL_SECONDS = int(
    os.getenv("WORKER_STALE_CLAIM_REAPER_INTERVAL_SECONDS", "60")
)
WORKER_STALE_CLAIM_REAPER_BATCH_SIZE = int(os.getenv("WORKER_STALE_CLAIM_REAPER_BATCH_SIZE", "100"))
if WORKER_CLAIM_LEASE_SECONDS <= 0:
    raise RuntimeError("WORKER_CLAIM_LEASE_SECONDS must be positive")
if (
    WORKER_CLAIM_HEARTBEAT_INTERVAL_SECONDS <= 0
    or WORKER_CLAIM_HEARTBEAT_INTERVAL_SECONDS * 3 > WORKER_CLAIM_LEASE_SECONDS
):
    raise RuntimeError(
        "WORKER_CLAIM_HEARTBEAT_INTERVAL_SECONDS must be positive and no more than one third "
        "of WORKER_CLAIM_LEASE_SECONDS"
    )
if WORKER_STALE_CLAIM_REAPER_INTERVAL_SECONDS <= 0:
    raise RuntimeError("WORKER_STALE_CLAIM_REAPER_INTERVAL_SECONDS must be positive")
if WORKER_STALE_CLAIM_REAPER_BATCH_SIZE <= 0:
    raise RuntimeError("WORKER_STALE_CLAIM_REAPER_BATCH_SIZE must be positive")

# These handlers are safe to replay after an uncertain worker outcome. Workflow
# approval transitions are guarded, and remote cleanup/reconciliation is idempotent.
WORKER_STALE_CLAIM_RETRY_SAFE_JOB_TYPES = frozenset(
    {
        JobType.AI_SEND_EMAIL.value,
        JobType.FORM_SUBMISSION_WORKFLOW.value,
        JobType.WORKFLOW_APPROVAL_EXPIRY.value,
        JobType.DONOR_INTAKE_PROMOTE.value,
        JobType.GOOGLE_TASK_REMOTE_DELETE.value,
        JobType.GOOGLE_TASK_CREATION_RECONCILE.value,
        JobType.APPOINTMENT_GOOGLE_SYNC.value,
        JobType.APPOINTMENT_EXPIRE.value,
        JobType.STORAGE_DELETE.value,
    }
)


class _ClaimHeartbeat:
    def __init__(self, stop_event: threading.Event, thread: threading.Thread) -> None:
        self._stop_event = stop_event
        self._thread = thread

    def stop(self) -> None:
        self._stop_event.set()
        self._thread.join(timeout=1)


def _run_claim_heartbeat(
    *,
    job_id: UUID,
    claim_token: UUID,
    stop_event: threading.Event,
) -> None:
    while not stop_event.wait(WORKER_CLAIM_HEARTBEAT_INTERVAL_SECONDS):
        with SessionLocal() as heartbeat_db:
            try:
                if not job_service.heartbeat_job_claim(
                    heartbeat_db,
                    job_id=job_id,
                    claim_token=claim_token,
                ):
                    logger.warning("Stopped heartbeat after claim was lost for job %s", job_id)
                    return
            except Exception:
                heartbeat_db.rollback()
                logger.exception("Job claim heartbeat failed for job %s", job_id)


def _start_claim_heartbeat(*, job_id: UUID, claim_token: UUID) -> _ClaimHeartbeat:
    stop_event = threading.Event()
    thread = threading.Thread(
        target=_run_claim_heartbeat,
        kwargs={
            "job_id": job_id,
            "claim_token": claim_token,
            "stop_event": stop_event,
        },
        name=f"job-claim-heartbeat-{job_id}",
        daemon=True,
    )
    thread.start()
    return _ClaimHeartbeat(stop_event, thread)


def parse_worker_job_types(raw: str | None) -> list[str] | None:
    if raw is None:
        return None
    if not raw.strip():
        return None
    allowed_values = {job.value for job in JobType}
    values: list[str] = []
    seen = set()
    for item in raw.split(","):
        token = item.strip()
        if not token:
            continue
        token_norm = token.lower()
        resolved = None
        if token_norm in allowed_values:
            resolved = token_norm
        else:
            try:
                resolved = JobType[token.upper()].value
            except KeyError:
                resolved = None
        if resolved and resolved not in seen:
            seen.add(resolved)
            values.append(resolved)
    return values if values else []


WORKER_JOB_TYPES = parse_worker_job_types(os.getenv("WORKER_JOB_TYPES"))


def _claimed_job_types() -> list[str] | None:
    # Scan job types stay claimable in remote mode: their handlers dispatch the dedicated
    # Cloud Run scan job with the claim token, so scheduled retries and first scans of
    # public uploads start without waiting for a request-path dispatch.
    return WORKER_JOB_TYPES


def _log_job_failure(job, exception: Exception) -> None:
    """Log retries at warning level and dead-letter failures at error level."""
    is_final_failure = job.status == JobStatus.FAILED.value
    exception_name = type(exception).__name__
    if is_final_failure:
        logger.error(
            "Job %s failed permanently (type=%s, job_status=%s, final=true): %s",
            job.id,
            job.job_type,
            job.status,
            exception_name,
        )
        return

    logger.warning(
        "Job %s failed and will retry (type=%s, job_status=%s, final=false): %s",
        job.id,
        job.job_type,
        job.status,
        exception_name,
    )


def maybe_schedule_google_calendar_sync_jobs(
    db,
    *,
    now: datetime,
    last_run_at: datetime | None,
) -> datetime | None:
    """
    Best-effort fallback scheduler for Google Calendar/Tasks sync jobs.

    This keeps sync running even when external cron isn't configured.
    """
    if not GOOGLE_CALENDAR_SYNC_FALLBACK_ENABLED:
        return last_run_at

    interval_seconds = max(1, GOOGLE_CALENDAR_SYNC_FALLBACK_INTERVAL_SECONDS)
    if last_run_at and now < (last_run_at + timedelta(seconds=interval_seconds)):
        return last_run_at

    from app.services import google_calendar_sync_service

    counts = google_calendar_sync_service.schedule_google_calendar_sync_jobs(
        db=db,
        now=now,
    )
    logger.info(
        "Google sync fallback scheduled (connected=%s calendar_jobs=%s task_jobs=%s watch_jobs=%s)",
        counts["connected_users"],
        counts["jobs_created"],
        counts["task_jobs_created"],
        counts["watch_jobs_created"],
    )
    return now


def maybe_schedule_gmail_sync_jobs(
    db,
    *,
    now: datetime,
    last_run_at: datetime | None,
) -> datetime | None:
    """
    Best-effort fallback scheduler for Gmail mailbox history sync jobs.

    This keeps ticketing email ingestion running when external cron is not configured.
    """
    if not GMAIL_SYNC_FALLBACK_ENABLED:
        return last_run_at

    interval_seconds = max(1, GMAIL_SYNC_FALLBACK_INTERVAL_SECONDS)
    if last_run_at and now < (last_run_at + timedelta(seconds=interval_seconds)):
        return last_run_at

    from app.services import ticketing_service

    counts = ticketing_service.schedule_incremental_sync_jobs(db)
    logger.info(
        "Gmail sync fallback scheduled (mailboxes=%s jobs=%s watch_jobs=%s)",
        counts["mailboxes_checked"],
        counts["jobs_created"],
        counts.get("watch_jobs_created", 0),
    )
    return now


def maybe_schedule_workflow_sweep_jobs(
    db,
    *,
    now: datetime,
    last_run_at: datetime | None,
) -> datetime | None:
    """Best-effort fallback scheduler for time-based workflow triggers."""
    if not WORKFLOW_SWEEP_FALLBACK_ENABLED:
        return last_run_at

    interval_seconds = max(1, WORKFLOW_SWEEP_FALLBACK_INTERVAL_SECONDS)
    if last_run_at and now < (last_run_at + timedelta(seconds=interval_seconds)):
        return last_run_at

    from sqlalchemy.exc import IntegrityError

    from app.services import org_service, workflow_triggers

    bucket = now.astimezone(UTC).strftime("%Y%m%dT%H%MZ")
    jobs_created = 0
    duplicates_skipped = 0
    # Job scheduling commits or rolls back, which expires ORM objects still in this loop.
    org_ids = [org.id for org in org_service.list_orgs(db)]
    for org_id in org_ids:
        if not workflow_triggers.has_due_scheduled_workflows(
            db,
            org_id,
            evaluated_at=now,
        ):
            continue
        idempotency_key = f"workflow-sweep:scheduled:{org_id}:{bucket}"
        try:
            existing = job_service.get_job_by_idempotency_key(
                db,
                org_id=org_id,
                idempotency_key=idempotency_key,
            )
            if existing is not None:
                duplicates_skipped += 1
                continue
            job_service.schedule_job(
                db=db,
                org_id=org_id,
                job_type=JobType.WORKFLOW_SWEEP,
                payload={
                    "org_id": str(org_id),
                    "sweep_type": "scheduled",
                    "evaluated_at": now.isoformat(),
                },
                run_at=now,
                idempotency_key=idempotency_key,
            )
            jobs_created += 1
        except IntegrityError:
            db.rollback()
            duplicates_skipped += 1

    logger.info(
        "Workflow sweep fallback scheduled (organizations=%s jobs=%s duplicates=%s)",
        len(org_ids),
        jobs_created,
        duplicates_skipped,
    )
    return now


def maybe_schedule_twilio_readiness_refresh_jobs(
    db,
    *,
    now: datetime,
    last_run_at: datetime | None,
) -> datetime | None:
    """Periodic no-send Twilio readiness refresh so provider evidence never expires mid-send."""
    if not TWILIO_READINESS_REFRESH_ENABLED:
        return last_run_at

    interval_seconds = max(1, TWILIO_READINESS_REFRESH_INTERVAL_SECONDS)
    if last_run_at and now < (last_run_at + timedelta(seconds=interval_seconds)):
        return last_run_at

    from app.services import twilio_readiness_orchestration_service

    queued = twilio_readiness_orchestration_service.queue_due_refreshes(
        db,
        now=now,
        limit=max(1, TWILIO_READINESS_REFRESH_BATCH_SIZE),
    )
    if queued:
        logger.info("Twilio readiness refresh scheduled (jobs=%s)", queued)
    return now


def maybe_schedule_workflow_maintenance_jobs(
    db,
    *,
    now: datetime,
    last_run_at: datetime | None,
) -> datetime | None:
    """Best-effort hourly fallback for inactivity, task, and appointment time workflow triggers."""
    if not WORKFLOW_MAINTENANCE_FALLBACK_ENABLED:
        return last_run_at

    interval_seconds = max(1, WORKFLOW_MAINTENANCE_FALLBACK_INTERVAL_SECONDS)
    if last_run_at and now < (last_run_at + timedelta(seconds=interval_seconds)):
        return last_run_at

    from sqlalchemy.exc import IntegrityError

    from app.services import org_service, workflow_triggers

    utc_now = now.astimezone(UTC)
    daily_bucket = utc_now.strftime("%Y%m%d")
    hourly_bucket = utc_now.strftime("%Y%m%dT%HZ")
    sweep_types = ("inactivity", "task_due", "task_overdue", "appointment_time")
    hourly_sweep_types = {"task_due", "appointment_time"}
    jobs_created = 0
    duplicates_skipped = 0
    # Scheduling commits or rolls back, expiring ORM rows that may then be deleted.
    org_ids = [org.id for org in org_service.list_orgs(db)]
    for org_id in org_ids:
        enabled_trigger_types = workflow_triggers.get_enabled_workflow_trigger_types(db, org_id)
        for sweep_type in sweep_types:
            if sweep_type not in enabled_trigger_types:
                continue
            bucket = hourly_bucket if sweep_type in hourly_sweep_types else daily_bucket
            idempotency_key = f"workflow-sweep:{sweep_type}:{org_id}:{bucket}"
            try:
                existing = job_service.get_job_by_idempotency_key(
                    db,
                    org_id=org_id,
                    idempotency_key=idempotency_key,
                )
                if existing is not None:
                    duplicates_skipped += 1
                    continue
                job_service.schedule_job(
                    db=db,
                    org_id=org_id,
                    job_type=JobType.WORKFLOW_SWEEP,
                    payload={"org_id": str(org_id), "sweep_type": sweep_type},
                    run_at=now,
                    idempotency_key=idempotency_key,
                )
                jobs_created += 1
            except IntegrityError:
                db.rollback()
                duplicates_skipped += 1

    logger.info(
        "Workflow maintenance fallback scheduled (organizations=%s jobs=%s duplicates=%s)",
        len(org_ids),
        jobs_created,
        duplicates_skipped,
    )
    return now


def maybe_schedule_notification_digest_jobs(
    db,
    *,
    now: datetime,
    last_run_at: datetime | None,
) -> datetime | None:
    """Queue each organization's daily digest job once its morning send window opens."""
    if not NOTIFICATION_DIGEST_ENABLED:
        return last_run_at

    interval_seconds = max(1, NOTIFICATION_DIGEST_INTERVAL_SECONDS)
    if last_run_at and now < (last_run_at + timedelta(seconds=interval_seconds)):
        return last_run_at

    from app.services import notification_digest_service

    scheduled = notification_digest_service.schedule_due_digest_jobs(db, now)
    if scheduled:
        logger.info("Notification digest jobs scheduled (organizations=%s)", scheduled)
    return now


def maybe_schedule_workflow_approval_expiry_jobs(
    db,
    *,
    now: datetime,
    last_run_at: datetime | None,
) -> datetime | None:
    """Best-effort fallback scheduler for expired workflow approvals."""
    if not WORKFLOW_APPROVAL_EXPIRY_FALLBACK_ENABLED:
        return last_run_at

    interval_seconds = max(1, WORKFLOW_APPROVAL_EXPIRY_FALLBACK_INTERVAL_SECONDS)
    if last_run_at and now < (last_run_at + timedelta(seconds=interval_seconds)):
        return last_run_at

    from sqlalchemy.exc import IntegrityError

    from app.db.enums import TaskStatus, TaskType
    from app.db.models import Task
    from app.services import org_service

    utc_now = now.astimezone(UTC)
    bucket_start = utc_now.replace(
        minute=(utc_now.minute // 5) * 5,
        second=0,
        microsecond=0,
    )
    bucket = bucket_start.strftime("%Y%m%dT%H%MZ")
    jobs_created = 0
    duplicates_skipped = 0
    # Scheduling commits or rolls back, expiring ORM rows that may then be deleted.
    org_ids = [org.id for org in org_service.list_orgs(db)]
    for org_id in org_ids:
        has_due_approval = (
            db.query(Task.id)
            .filter(
                Task.organization_id == org_id,
                Task.task_type == TaskType.WORKFLOW_APPROVAL.value,
                Task.status.in_([TaskStatus.PENDING.value, TaskStatus.IN_PROGRESS.value]),
                Task.due_at < utc_now,
            )
            .first()
            is not None
        )
        if not has_due_approval:
            continue

        idempotency_key = f"workflow-approval-expiry:{org_id}:{bucket}"
        try:
            existing = job_service.get_job_by_idempotency_key(
                db,
                org_id=org_id,
                idempotency_key=idempotency_key,
            )
            if existing is not None:
                duplicates_skipped += 1
                continue
            job_service.schedule_job(
                db=db,
                org_id=org_id,
                job_type=JobType.WORKFLOW_APPROVAL_EXPIRY,
                payload={"org_id": str(org_id)},
                run_at=now,
                idempotency_key=idempotency_key,
            )
            jobs_created += 1
        except IntegrityError:
            db.rollback()
            duplicates_skipped += 1

    logger.info(
        "Workflow approval expiry fallback scheduled (organizations=%s jobs=%s duplicates=%s)",
        len(org_ids),
        jobs_created,
        duplicates_skipped,
    )
    return now


def _ensure_attachment_scanner_available() -> None:
    if scan_dispatch_service.remote_scan_dispatch_configured():
        logger.info("Attachment scanning delegated to dedicated Cloud Run job")
        return
    if settings.ATTACHMENT_SCAN_ENABLED and not settings.is_dev:
        from app.jobs.scan_attachment import get_available_scanner

        scanner = get_available_scanner()
        if not scanner:
            raise RuntimeError(
                "ATTACHMENT_SCAN_ENABLED is true but no ClamAV scanner was found "
                "(expected clamdscan or clamscan in PATH)."
            )
        logger.info("Attachment scanning enabled; using %s", scanner)


def _sync_clamav_signatures() -> None:
    if scan_dispatch_service.remote_scan_dispatch_configured():
        return
    if settings.ATTACHMENT_SCAN_ENABLED and not settings.is_dev:
        from app.services import clamav_signature_service

        try:
            clamav_signature_service.ensure_signatures()
        except Exception as exc:
            logger.warning("ClamAV signature sync failed: %s", exception_summary(exc))


async def process_job(db, job) -> bool:
    """Process a single job based on its type."""
    logger.info("Processing job %s (type=%s, attempt=%s)", job.id, job.job_type, job.attempts)
    handler = resolve_job_handler(job.job_type)
    result = await handler(db, job)
    return result is not False


def _resolve_integration_keys(db, job, integration_type) -> list[str]:
    from app.db.enums import IntegrationType

    payload = job.payload or {}
    keys: list[str] = []

    if integration_type in (
        IntegrationType.META_HIERARCHY,
        IntegrationType.META_SPEND,
    ):
        ad_account_id = payload.get("ad_account_id")
        if ad_account_id:
            try:
                ad_account_uuid = UUID(ad_account_id)
            except TypeError, ValueError:
                keys.append(str(ad_account_id))
            else:
                from app.db.models import MetaAdAccount

                ad_account = (
                    db.query(MetaAdAccount).filter(MetaAdAccount.id == ad_account_uuid).first()
                )
                if ad_account and ad_account.ad_account_external_id:
                    keys.append(ad_account.ad_account_external_id)
                else:
                    keys.append(str(ad_account_uuid))

    elif integration_type == IntegrationType.META_FORMS:
        page_id = payload.get("page_id") or payload.get("meta_page_id")
        if page_id:
            keys.append(str(page_id))
        page_ids = payload.get("page_ids")
        if isinstance(page_ids, list):
            keys.extend(str(page_id) for page_id in page_ids if page_id)

    elif integration_type == IntegrationType.ZAPIER:
        webhook_id = payload.get("webhook_id")
        if webhook_id:
            keys.append(str(webhook_id))
        else:
            keys.append("outbound")

    elif integration_type == IntegrationType.META_CRM_DATASET:
        dataset_id = payload.get("dataset_id")
        if dataset_id:
            keys.append(str(dataset_id))
        else:
            keys.append("dataset")

    elif integration_type == IntegrationType.WORKER:
        mailbox_id = payload.get("mailbox_id")
        if mailbox_id:
            keys.append(f"mailbox:{mailbox_id}")
        ticket_id = payload.get("ticket_id")
        if ticket_id:
            keys.append(f"ticket:{ticket_id}")
        if payload.get("mode") == "reply":
            keys.append("ticket_outbound_reply")
        elif payload.get("mode") == "compose":
            keys.append("ticket_outbound_compose")
        if not keys:
            keys.append(str(job.job_type))

    else:
        page_id = payload.get("page_id") or payload.get("meta_page_id")
        if page_id:
            keys.append(str(page_id))

    # De-dupe while preserving order
    return list(dict.fromkeys(keys))


def _record_job_success(db, job) -> None:
    """Record successful job for integration health."""
    from app.db.enums import IntegrationType
    from app.services import ops_service

    should_record_integration_success = True
    if job.job_type == JobType.ZAPIER_STAGE_EVENT.value:
        try:
            from app.services import zapier_monitor_service

            should_record_integration_success = zapier_monitor_service.mark_job_delivered(
                db=db,
                job_id=job.id,
                attempts=job.attempts,
            )
        except Exception as e:
            logger.warning("Failed to mark Zapier outbound event delivered: %s", e)
    if job.job_type == JobType.META_CRM_DATASET_EVENT.value:
        try:
            from app.services import meta_crm_dataset_monitor_service

            should_record_integration_success = meta_crm_dataset_monitor_service.mark_job_delivered(
                db=db,
                job_id=job.id,
                attempts=job.attempts,
            )
        except Exception as e:
            logger.warning("Failed to mark Meta CRM dataset event delivered: %s", e)

    if not should_record_integration_success:
        return

    # Map job types to integration types
    job_to_integration = {
        JobType.META_LEAD_FETCH.value: IntegrationType.META_LEADS,
        JobType.META_LEAD_REPROCESS_FORM.value: IntegrationType.META_LEADS,
        JobType.META_CAPI_EVENT.value: IntegrationType.META_CAPI,
        JobType.META_CRM_DATASET_EVENT.value: IntegrationType.META_CRM_DATASET,
        JobType.META_HIERARCHY_SYNC.value: IntegrationType.META_HIERARCHY,
        JobType.META_SPEND_SYNC.value: IntegrationType.META_SPEND,
        JobType.META_FORM_SYNC.value: IntegrationType.META_FORMS,
        JobType.ZAPIER_STAGE_EVENT.value: IntegrationType.ZAPIER,
        JobType.MAILBOX_BACKFILL.value: IntegrationType.WORKER,
        JobType.MAILBOX_HISTORY_SYNC.value: IntegrationType.WORKER,
        JobType.MAILBOX_WATCH_REFRESH.value: IntegrationType.WORKER,
        JobType.EMAIL_OCCURRENCE_FETCH_RAW.value: IntegrationType.WORKER,
        JobType.EMAIL_OCCURRENCE_PARSE.value: IntegrationType.WORKER,
        JobType.EMAIL_OCCURRENCE_STITCH.value: IntegrationType.WORKER,
        JobType.TICKET_APPLY_LINKING.value: IntegrationType.WORKER,
        JobType.TICKET_OUTBOUND_SEND.value: IntegrationType.WORKER,
    }

    integration_type = job_to_integration.get(job.job_type)
    if integration_type and job.organization_id:
        try:
            keys = _resolve_integration_keys(db, job, integration_type)
            if not keys:
                ops_service.record_success(
                    db=db,
                    org_id=job.organization_id,
                    integration_type=integration_type,
                    integration_key=None,
                )
            else:
                for key in keys:
                    ops_service.record_success(
                        db=db,
                        org_id=job.organization_id,
                        integration_type=integration_type,
                        integration_key=key,
                    )
        except Exception as e:
            logger.warning("Failed to record job success: %s", e)


def _record_job_failure(db, job, error_msg: str, exception: Exception | None = None) -> None:
    """Record failed job for integration health and create alert if final failure."""
    from app.db.enums import AlertSeverity, AlertType, IntegrationType
    from app.services import alert_service, ops_service

    if job.job_type == JobType.ZAPIER_STAGE_EVENT.value:
        try:
            from app.services import zapier_monitor_service

            zapier_monitor_service.mark_job_failed(
                db=db,
                job_id=job.id,
                job_status=job.status,
                attempts=job.attempts,
                error_message=error_msg,
            )
        except Exception as e:
            logger.warning("Failed to mark Zapier outbound event failed: %s", e)
    if job.job_type == JobType.META_CRM_DATASET_EVENT.value:
        try:
            from app.services import meta_crm_dataset_monitor_service

            meta_crm_dataset_monitor_service.mark_job_failed(
                db=db,
                job_id=job.id,
                job_status=job.status,
                attempts=job.attempts,
                error_message=error_msg,
            )
        except Exception as e:
            logger.warning("Failed to mark Meta CRM dataset event failed: %s", e)

    if not job.organization_id:
        return

    try:
        # Map job types to integration types (for health tracking)
        job_to_integration = {
            JobType.META_LEAD_FETCH.value: IntegrationType.META_LEADS,
            JobType.META_LEAD_REPROCESS_FORM.value: IntegrationType.META_LEADS,
            JobType.META_CAPI_EVENT.value: IntegrationType.META_CAPI,
            JobType.META_CRM_DATASET_EVENT.value: IntegrationType.META_CRM_DATASET,
            JobType.META_HIERARCHY_SYNC.value: IntegrationType.META_HIERARCHY,
            JobType.META_SPEND_SYNC.value: IntegrationType.META_SPEND,
            JobType.META_FORM_SYNC.value: IntegrationType.META_FORMS,
            JobType.ZAPIER_STAGE_EVENT.value: IntegrationType.ZAPIER,
            JobType.MAILBOX_BACKFILL.value: IntegrationType.WORKER,
            JobType.MAILBOX_HISTORY_SYNC.value: IntegrationType.WORKER,
            JobType.MAILBOX_WATCH_REFRESH.value: IntegrationType.WORKER,
            JobType.EMAIL_OCCURRENCE_FETCH_RAW.value: IntegrationType.WORKER,
            JobType.EMAIL_OCCURRENCE_PARSE.value: IntegrationType.WORKER,
            JobType.EMAIL_OCCURRENCE_STITCH.value: IntegrationType.WORKER,
            JobType.TICKET_APPLY_LINKING.value: IntegrationType.WORKER,
            JobType.TICKET_OUTBOUND_SEND.value: IntegrationType.WORKER,
        }

        integration_keys: list[str] = []

        # Record error in integration health (only for mapped types)
        integration_type = job_to_integration.get(job.job_type)
        if integration_type:
            integration_keys = _resolve_integration_keys(db, job, integration_type)
            if not integration_keys:
                ops_service.record_error(
                    db=db,
                    org_id=job.organization_id,
                    integration_type=integration_type,
                    error_message=error_msg,
                    integration_key=None,
                )
            else:
                for key in integration_keys:
                    ops_service.record_error(
                        db=db,
                        org_id=job.organization_id,
                        integration_type=integration_type,
                        error_message=error_msg,
                        integration_key=key,
                    )

        # Create alert if this is the final failure (max attempts reached)
        if job.attempts >= job.max_attempts:
            # Map to alert types
            alert_type_map = {
                JobType.META_LEAD_FETCH.value: AlertType.META_FETCH_FAILED,
                JobType.META_CAPI_EVENT.value: AlertType.META_API_ERROR,
                JobType.META_CRM_DATASET_EVENT.value: AlertType.META_API_ERROR,
                JobType.SEND_EMAIL.value: AlertType.EMAIL_SEND_FAILED,
                JobType.CAMPAIGN_SEND.value: AlertType.EMAIL_SEND_FAILED,
                JobType.WORKFLOW_EMAIL.value: AlertType.EMAIL_SEND_FAILED,
                JobType.TICKET_OUTBOUND_SEND.value: AlertType.EMAIL_SEND_FAILED,
                JobType.WEBHOOK_RETRY.value: AlertType.WEBHOOK_DELIVERY_FAILED,
                JobType.AI_CHAT.value: AlertType.AI_PROVIDER_ERROR,
                JobType.INTERVIEW_TRANSCRIPTION.value: AlertType.TRANSCRIPTION_FAILED,
                JobType.ZAPIER_STAGE_EVENT.value: AlertType.WEBHOOK_DELIVERY_FAILED,
                JobType.MAILBOX_BACKFILL.value: AlertType.INTEGRATION_API_ERROR,
                JobType.MAILBOX_HISTORY_SYNC.value: AlertType.INTEGRATION_API_ERROR,
                JobType.MAILBOX_WATCH_REFRESH.value: AlertType.INTEGRATION_API_ERROR,
                JobType.EMAIL_OCCURRENCE_FETCH_RAW.value: AlertType.INTEGRATION_API_ERROR,
                JobType.EMAIL_OCCURRENCE_PARSE.value: AlertType.INTEGRATION_API_ERROR,
                JobType.EMAIL_OCCURRENCE_STITCH.value: AlertType.INTEGRATION_API_ERROR,
                JobType.TICKET_APPLY_LINKING.value: AlertType.INTEGRATION_API_ERROR,
            }
            alert_type = alert_type_map.get(job.job_type, AlertType.WORKER_JOB_FAILED)

            # Use actual exception class name for fingerprinting
            error_class = type(exception).__name__ if exception else "UnknownError"

            alert_service.record_alert_isolated(
                org_id=job.organization_id,
                alert_type=alert_type,
                severity=AlertSeverity.ERROR,
                title=f"{job.job_type} failed after {job.attempts} attempts",
                message=error_msg[:500],
                integration_key=integration_keys[0] if integration_keys else None,
                error_class=error_class,
            )
    except Exception as e:
        logger.warning("Failed to record job failure: %s", e)


def _is_meta_rate_limit_error(job, error_msg: str) -> bool:
    from app.db.enums import JobType
    from app.services import meta_token_service

    if job.job_type not in (
        JobType.META_SPEND_SYNC.value,
        JobType.META_HIERARCHY_SYNC.value,
        JobType.META_FORM_SYNC.value,
        JobType.META_LEAD_FETCH.value,
    ):
        return False

    category = meta_token_service.classify_meta_error(Exception(error_msg))
    return category == meta_token_service.ErrorCategory.RATE_LIMIT


def _rate_limit_backoff_seconds(attempts: int) -> int:
    # Exponential backoff with jitter, capped at 1 hour
    base = 60
    delay = min(3600, base * (2 ** max(attempts - 1, 0)))
    jitter = secrets.randbelow(31)
    return delay + jitter


def _mark_send_email_failed(db, job, error_msg: str) -> None:
    """Project a legacy email failure without crossing the job's tenant boundary."""
    email_log_id = (job.payload or {}).get("email_log_id")
    if not email_log_id:
        return
    try:
        parsed_email_log_id = UUID(email_log_id)
    except TypeError, ValueError:
        return

    email_log = (
        db.query(EmailLog)
        .filter(
            EmailLog.id == parsed_email_log_id,
            EmailLog.organization_id == job.organization_id,
        )
        .first()
    )
    if email_log:
        email_service.mark_email_failed(db, email_log, error_msg)


async def worker_loop(stop_event: asyncio.Event | None = None) -> None:
    """Main worker loop - polls for and processes pending jobs."""
    from app.services import ai_provider

    # Jobs have no platform request timeout, so Gen AI calls keep the long limit.
    with ai_provider.worker_genai_timeout():
        await _worker_loop(stop_event)


async def _worker_loop(stop_event: asyncio.Event | None = None) -> None:
    if WORKER_CUTOVER_HOLD:
        logger.warning(
            "Worker cutover hold is active; scheduling, cleanup, and job claims are disabled"
        )
        hold_stop_event = stop_event or asyncio.Event()
        await hold_stop_event.wait()
        logger.info("Worker cutover hold stopped")
        return

    claimed_job_types = _claimed_job_types()
    if claimed_job_types is None:
        job_types_display = "all"
    elif claimed_job_types:
        job_types_display = ",".join(claimed_job_types)
    else:
        job_types_display = "none"
    scan_mode = (
        "remote-dispatch"
        if scan_dispatch_service.remote_scan_dispatch_configured()
        else "in-process"
    )
    logger.info(
        "Worker starting (poll interval: %ss, batch size: %s, job types: %s, scans: %s)",
        POLL_INTERVAL_SECONDS,
        BATCH_SIZE,
        job_types_display,
        scan_mode,
    )

    last_session_cleanup = datetime.min.replace(tzinfo=UTC)
    last_google_sync_schedule: datetime | None = None
    last_gmail_sync_schedule: datetime | None = None
    last_workflow_sweep_schedule: datetime | None = None
    last_workflow_maintenance_schedule: datetime | None = None
    last_workflow_approval_expiry_schedule: datetime | None = None
    last_notification_digest_schedule: datetime | None = None
    last_twilio_readiness_refresh_schedule: datetime | None = None
    email_delivery_worker_id = (
        f"{os.getenv('HOSTNAME', 'worker')}:{os.getpid()}:{secrets.token_hex(4)}"
    )
    messaging_delivery_worker_id = (
        f"messaging:{os.getenv('HOSTNAME', 'worker')}:{os.getpid()}:{secrets.token_hex(4)}"
    )
    last_stale_claim_recovery = datetime.min.replace(tzinfo=UTC)

    while stop_event is None or not stop_event.is_set():
        if EMAIL_DELIVERY_DISPATCH_ENABLED:
            try:
                for _batch_index in range(EMAIL_DELIVERY_MAX_BATCHES_PER_TICK):
                    summary = await email_delivery_dispatch.dispatch_due_delivery_batch(
                        session_factory=SessionLocal,
                        worker_id=email_delivery_worker_id,
                        limit=EMAIL_DELIVERY_BATCH_SIZE,
                        lease_for=timedelta(seconds=EMAIL_DELIVERY_LEASE_SECONDS),
                    )
                    if summary.claimed:
                        logger.info(
                            "Email delivery batch processed "
                            "(claimed=%s sent=%s retry_scheduled=%s failed=%s "
                            "cancelled=%s lease_lost=%s unexpected_errors=%s)",
                            summary.claimed,
                            summary.sent,
                            summary.retry_scheduled,
                            summary.failed,
                            summary.cancelled,
                            summary.lease_lost,
                            summary.unexpected_errors,
                        )
                    if summary.claimed < EMAIL_DELIVERY_BATCH_SIZE:
                        break
            except Exception:
                logger.exception("Email delivery batch failed")

        if MESSAGING_DELIVERY_DISPATCH_ENABLED:
            try:
                with SessionLocal() as recovery_db:
                    recovered = messaging_delivery_service.recover_expired_delivery_leases(
                        recovery_db,
                        limit=100,
                    )
                    if recovered:
                        logger.warning(
                            "Messaging delivery leases moved to reconciliation (count=%s)",
                            recovered,
                        )
                for _batch_index in range(MESSAGING_DELIVERY_MAX_BATCHES_PER_TICK):
                    summary = await messaging_dispatch_service.dispatch_due_delivery_batch(
                        session_factory=SessionLocal,
                        worker_id=messaging_delivery_worker_id,
                        limit=MESSAGING_DELIVERY_BATCH_SIZE,
                        lease_for=timedelta(seconds=MESSAGING_DELIVERY_LEASE_SECONDS),
                    )
                    if summary.claimed:
                        logger.info(
                            "Messaging delivery batch processed "
                            "(claimed=%s submitted=%s retry_scheduled=%s deferred=%s "
                            "failed=%s cancelled=%s reconciliation_required=%s "
                            "lease_lost=%s unexpected_errors=%s)",
                            summary.claimed,
                            summary.submitted,
                            summary.retry_scheduled,
                            summary.deferred,
                            summary.failed,
                            summary.cancelled,
                            summary.reconciliation_required,
                            summary.lease_lost,
                            summary.unexpected_errors,
                        )
                    if summary.claimed < MESSAGING_DELIVERY_BATCH_SIZE:
                        break
            except Exception:
                logger.exception("Messaging delivery batch failed")

        with SessionLocal() as db:
            try:
                now = datetime.now(UTC)
                if now - last_stale_claim_recovery >= timedelta(
                    seconds=WORKER_STALE_CLAIM_REAPER_INTERVAL_SECONDS
                ):
                    try:
                        recovery_counts = job_service.recover_stale_worker_claims(
                            db,
                            stale_before=now - timedelta(seconds=WORKER_CLAIM_LEASE_SECONDS),
                            recovered_at=now,
                            retry_safe_job_types=WORKER_STALE_CLAIM_RETRY_SAFE_JOB_TYPES,
                            limit=WORKER_STALE_CLAIM_REAPER_BATCH_SIZE,
                        )
                        if recovery_counts["requeued"] or recovery_counts["quarantined"]:
                            logger.warning(
                                "Recovered stale worker claims (requeued=%s quarantined=%s)",
                                recovery_counts["requeued"],
                                recovery_counts["quarantined"],
                            )
                        scan_recovery = (
                            scan_claim_recovery_service.recover_stale_remote_scan_claims(
                                db,
                                now=now,
                                limit=WORKER_STALE_CLAIM_REAPER_BATCH_SIZE,
                            )
                        )
                        if scan_recovery.total:
                            logger.warning(
                                "Recovered stale remote scan claims "
                                "(completed=%s requeued=%s quarantined=%s)",
                                scan_recovery.completed,
                                scan_recovery.requeued,
                                scan_recovery.quarantined,
                            )
                    except Exception:
                        db.rollback()
                        logger.exception("Stale worker claim recovery failed")
                    last_stale_claim_recovery = now

                try:
                    last_google_sync_schedule = maybe_schedule_google_calendar_sync_jobs(
                        db,
                        now=now,
                        last_run_at=last_google_sync_schedule,
                    )
                except Exception:
                    logger.exception("Google sync fallback scheduling failed")

                try:
                    last_gmail_sync_schedule = maybe_schedule_gmail_sync_jobs(
                        db,
                        now=now,
                        last_run_at=last_gmail_sync_schedule,
                    )
                except Exception:
                    logger.exception("Gmail sync fallback scheduling failed")

                try:
                    last_workflow_sweep_schedule = maybe_schedule_workflow_sweep_jobs(
                        db,
                        now=now,
                        last_run_at=last_workflow_sweep_schedule,
                    )
                except Exception:
                    logger.exception("Workflow sweep fallback scheduling failed")

                try:
                    last_workflow_maintenance_schedule = maybe_schedule_workflow_maintenance_jobs(
                        db,
                        now=now,
                        last_run_at=last_workflow_maintenance_schedule,
                    )
                except Exception:
                    logger.exception("Workflow maintenance fallback scheduling failed")

                try:
                    last_workflow_approval_expiry_schedule = (
                        maybe_schedule_workflow_approval_expiry_jobs(
                            db,
                            now=now,
                            last_run_at=last_workflow_approval_expiry_schedule,
                        )
                    )
                except Exception:
                    logger.exception("Workflow approval expiry fallback scheduling failed")

                try:
                    last_notification_digest_schedule = maybe_schedule_notification_digest_jobs(
                        db,
                        now=now,
                        last_run_at=last_notification_digest_schedule,
                    )
                except Exception:
                    logger.exception("Notification digest scheduling failed")

                try:
                    last_twilio_readiness_refresh_schedule = (
                        maybe_schedule_twilio_readiness_refresh_jobs(
                            db,
                            now=now,
                            last_run_at=last_twilio_readiness_refresh_schedule,
                        )
                    )
                except Exception:
                    logger.exception("Twilio readiness refresh scheduling failed")

                if now - last_session_cleanup >= timedelta(
                    seconds=SESSION_CLEANUP_INTERVAL_SECONDS
                ):
                    try:
                        from app.services import session_service

                        deleted = session_service.cleanup_all_expired_sessions(db)
                        if deleted:
                            logger.info("Cleaned up %d expired sessions", deleted)
                    except Exception as exc:
                        logger.warning("Session cleanup failed: %s", exc)
                    last_session_cleanup = now

                stale_reconciliation = job_service.recover_stale_resend_reconciliation_jobs(
                    db,
                    now=now,
                )
                if stale_reconciliation.inspected:
                    logger.warning(
                        "Recovered stale Resend reconciliation jobs "
                        "(inspected=%s requeued=%s failed=%s resolved=%s)",
                        stale_reconciliation.inspected,
                        stale_reconciliation.requeued,
                        stale_reconciliation.failed,
                        stale_reconciliation.resolved,
                    )

                for _ in range(BATCH_SIZE):
                    if stop_event is not None and stop_event.is_set():
                        break

                    jobs = job_service.claim_pending_jobs(
                        db,
                        limit=1,
                        job_types=claimed_job_types,
                    )
                    if not jobs:
                        break

                    logger.info("Found %s pending jobs", len(jobs))
                    job = jobs[0]
                    job_id = job.id
                    claim_token = job.claim_token
                    try:
                        heartbeat = (
                            _start_claim_heartbeat(job_id=job_id, claim_token=claim_token)
                            if claim_token is not None
                            else None
                        )
                        try:
                            should_mark_completed = await process_job(db, job)
                        finally:
                            if heartbeat is not None:
                                heartbeat.stop()
                        if should_mark_completed:
                            job = job_service.complete_claimed_job(
                                db,
                                job_id=job.id,
                                claim_token=claim_token,
                            )
                            logger.info("Job %s completed successfully", job.id)
                        else:
                            logger.info("Job %s delegated for out-of-process completion", job.id)
                            continue

                        # Record success for integration health (Meta jobs)
                        _record_job_success(db, job)

                    except Exception as e:
                        error_msg = safe_error_text(e)
                        retry_run_at = job.run_at
                        db.rollback()
                        job = job_service.fail_claimed_job(
                            db,
                            job_id=job_id,
                            claim_token=claim_token,
                            error=error_msg,
                            retry_run_at=retry_run_at,
                        )
                        _log_job_failure(job, e)

                        # Apply rate limit backoff for Meta throttling errors
                        if job.status == JobStatus.PENDING.value and _is_meta_rate_limit_error(
                            job, error_msg
                        ):
                            delay = _rate_limit_backoff_seconds(job.attempts)
                            job.run_at = datetime.now(UTC) + timedelta(seconds=delay)
                            db.commit()
                            logger.warning(
                                "Rate limit backoff applied for job %s: retrying in %ss",
                                job.id,
                                delay,
                            )

                        # Record failure for integration health and alerts
                        _record_job_failure(db, job, error_msg, exception=e)

                        # AI: scrub encrypted message payload after final failure
                        if (
                            job.job_type == JobType.AI_CHAT.value
                            and job.status == JobStatus.FAILED.value
                        ):
                            payload = job.payload or {}
                            payload.pop("message_encrypted", None)
                            job.payload = payload
                            db.commit()

                        # Also mark email as failed if applicable
                        if job.job_type == JobType.SEND_EMAIL.value:
                            _mark_send_email_failed(db, job, error_msg)

            except Exception as e:
                logger.error("Error in worker loop: %s", e)

        if stop_event is None:
            await asyncio.sleep(POLL_INTERVAL_SECONDS)
        elif not stop_event.is_set():
            try:
                await asyncio.wait_for(
                    stop_event.wait(),
                    timeout=POLL_INTERVAL_SECONDS,
                )
            except TimeoutError:
                pass


def main() -> None:
    """Entry point for the worker."""
    try:
        _sync_clamav_signatures()
        _ensure_attachment_scanner_available()
        asyncio.run(worker_loop())
    except KeyboardInterrupt:
        logger.info("Worker shutting down")
    except Exception:
        report_exception(monitoring.error_reporter)
        logger.exception(
            "Worker crashed",
            extra=build_log_context(
                request_id=os.getenv("CLOUD_RUN_TASK_INDEX"),
                route="worker",
                method="background",
            ),
        )
        raise


if __name__ == "__main__":
    main()
