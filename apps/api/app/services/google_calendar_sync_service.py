"""Google Calendar sync orchestration helpers.

Keeps router layers thin by moving model access + job enqueue logic into services.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import TypedDict
from uuid import UUID

from sqlalchemy.orm import Session

from app.db.enums import JobType
from app.db.models import Job, Membership, Organization, UserIntegration
from app.services import calendar_service, google_tasks_sync_service, job_service

logger = logging.getLogger(__name__)


class GoogleCalendarSyncScheduleCounts(TypedDict):
    connected_users: int
    jobs_created: int
    duplicates_skipped: int
    task_jobs_created: int
    task_duplicates_skipped: int
    watch_jobs_created: int
    watch_duplicates_skipped: int


def _scheduling_v2_enabled() -> bool:
    from app.core.config import settings

    return bool(getattr(settings, "SCHEDULING_V2_ENABLED", False))


def _schedule_v2_binding_jobs(
    db: Session,
    *,
    now: datetime,
) -> GoogleCalendarSyncScheduleCounts:
    """Schedule only explicit binding targets; never select a user's first org."""
    from app.db.models import CalendarBinding
    from app.services import calendar_binding_service

    bindings = (
        db.query(CalendarBinding)
        .join(Membership, Membership.user_id == CalendarBinding.user_id)
        .join(UserIntegration, UserIntegration.id == CalendarBinding.integration_id)
        .join(Organization, Organization.id == CalendarBinding.organization_id)
        .filter(
            CalendarBinding.is_active.is_(True),
            Membership.organization_id == CalendarBinding.organization_id,
            Membership.is_active.is_(True),
            UserIntegration.user_id == CalendarBinding.user_id,
            UserIntegration.integration_type == "google_calendar",
            UserIntegration.account_email == CalendarBinding.account_email,
            Organization.deleted_at.is_(None),
        )
        .all()
    )
    created = 0
    duplicates = 0
    watch_created = 0
    watch_duplicates = 0
    for binding in bindings:
        sync_job = calendar_binding_service.enqueue_binding_sync(
            db,
            binding_id=binding.id,
            org_id=binding.organization_id,
            commit=False,
            now=now,
        )
        if sync_job is not None:
            created += 1
        else:
            duplicates += 1
        watch_job = calendar_binding_service.enqueue_binding_watch_refresh(
            db,
            binding_id=binding.id,
            org_id=binding.organization_id,
            commit=False,
            now=now,
        )
        if watch_job is not None:
            watch_created += 1
        else:
            watch_duplicates += 1

    # Tasks remain user-scoped legacy behavior; V2 only retires ambiguous calendar routing.
    task_targets = (
        db.query(
            UserIntegration.user_id, Membership.organization_id, UserIntegration.granted_scopes
        )
        .join(Membership, Membership.user_id == UserIntegration.user_id)
        .join(Organization, Organization.id == Membership.organization_id)
        .filter(
            UserIntegration.integration_type == "google_calendar",
            Membership.is_active.is_(True),
            Organization.deleted_at.is_(None),
        )
        # The tasks-sync key has no organization; a fixed order keeps a user in
        # several organizations mapped to the same one in every pass.
        .order_by(UserIntegration.user_id, Membership.organization_id)
        .all()
    )
    sync_bucket = int(now.timestamp()) // (5 * 60)
    seen_task_users: set[UUID] = set()
    task_jobs_created = 0
    task_duplicates_skipped = 0
    for user_id, organization_id, granted_scopes in task_targets:
        if user_id in seen_task_users:
            continue
        seen_task_users.add(user_id)
        if google_tasks_sync_service.scopes_known_to_exclude_google_tasks(granted_scopes):
            task_duplicates_skipped += 1
            continue
        task_job = job_service.enqueue_job_if_absent(
            db,
            org_id=organization_id,
            job_type=JobType.GOOGLE_TASKS_SYNC,
            payload={"user_id": str(user_id)},
            run_at=now + timedelta(seconds=(user_id.int % 120)),
            idempotency_key=f"google-tasks-sync:{user_id}:{sync_bucket}",
            commit=False,
        )
        if task_job is not None:
            task_jobs_created += 1
        else:
            task_duplicates_skipped += 1
    db.commit()
    return {
        "connected_users": len(bindings),
        "jobs_created": created,
        "duplicates_skipped": duplicates,
        "task_jobs_created": task_jobs_created,
        "task_duplicates_skipped": task_duplicates_skipped,
        "watch_jobs_created": watch_created,
        "watch_duplicates_skipped": watch_duplicates,
    }


def schedule_google_calendar_sync_jobs(
    db: Session,
    *,
    now: datetime | None = None,
) -> GoogleCalendarSyncScheduleCounts:
    """Schedule reconciliation + watch-refresh jobs for connected users."""
    now = now or datetime.now(UTC)
    if _scheduling_v2_enabled():
        return _schedule_v2_binding_jobs(db, now=now)
    sync_bucket_seconds = 5 * 60
    sync_bucket = int(now.timestamp()) // sync_bucket_seconds
    watch_bucket_seconds = 60 * 60
    watch_bucket = int(now.timestamp()) // watch_bucket_seconds

    connected = (
        db.query(
            UserIntegration.user_id,
            Membership.organization_id,
            UserIntegration.granted_scopes,
        )
        .join(Membership, Membership.user_id == UserIntegration.user_id)
        .join(Organization, Organization.id == Membership.organization_id)
        .filter(
            UserIntegration.integration_type == "google_calendar",
            Membership.is_active.is_(True),
            Organization.deleted_at.is_(None),
        )
        .all()
    )

    # De-dupe by user to guard against accidental duplicate rows.
    seen_users = set()
    targets: list[tuple[str, str, object]] = []
    for user_id, org_id, granted_scopes in connected:
        key = str(user_id)
        if key in seen_users:
            continue
        seen_users.add(key)
        targets.append((str(user_id), str(org_id), granted_scopes))

    connected_users = len(targets)
    jobs_created = 0
    duplicates_skipped = 0
    task_jobs_created = 0
    task_duplicates_skipped = 0
    watch_jobs_created = 0
    watch_duplicates_skipped = 0

    candidate_idempotency_keys: set[str] = set()
    for user_id, _org_id, granted_scopes in targets:
        candidate_idempotency_keys.add(f"google-calendar-sync:{user_id}:{sync_bucket}")
        candidate_idempotency_keys.add(f"google-calendar-watch-refresh:{user_id}:{watch_bucket}")
        if not google_tasks_sync_service.scopes_known_to_exclude_google_tasks(granted_scopes):
            candidate_idempotency_keys.add(f"google-tasks-sync:{user_id}:{sync_bucket}")
    existing_idempotency_keys: set[str] = set()
    if candidate_idempotency_keys:
        existing_idempotency_keys = {
            key
            for (key,) in db.query(Job.idempotency_key)
            .filter(Job.idempotency_key.in_(candidate_idempotency_keys))
            .all()
        }

    def _enqueue_once(
        job_type: JobType, user_id: str, org_id: str, key: str, delay_window: int
    ) -> bool:
        """Return True when a job was created; a known or concurrent key creates nothing."""
        if key in existing_idempotency_keys:
            return False
        try:
            job = job_service.enqueue_job_if_absent(
                db,
                org_id=UUID(org_id),
                job_type=job_type,
                payload={"user_id": user_id},
                run_at=now + timedelta(seconds=(UUID(user_id).int % delay_window)),
                idempotency_key=key,
            )
        except Exception:
            db.rollback()
            logger.exception(
                "Failed to enqueue %s job for user=%s org=%s", job_type.value, user_id, org_id
            )
            raise
        existing_idempotency_keys.add(key)
        return job is not None

    for user_id, org_id, granted_scopes in targets:
        if _enqueue_once(
            JobType.GOOGLE_CALENDAR_SYNC,
            user_id,
            org_id,
            f"google-calendar-sync:{user_id}:{sync_bucket}",
            120,
        ):
            jobs_created += 1
        else:
            duplicates_skipped += 1

        if google_tasks_sync_service.scopes_known_to_exclude_google_tasks(granted_scopes):
            task_duplicates_skipped += 1
        elif _enqueue_once(
            JobType.GOOGLE_TASKS_SYNC,
            user_id,
            org_id,
            f"google-tasks-sync:{user_id}:{sync_bucket}",
            120,
        ):
            task_jobs_created += 1
        else:
            task_duplicates_skipped += 1

        if _enqueue_once(
            JobType.GOOGLE_CALENDAR_WATCH_REFRESH,
            user_id,
            org_id,
            f"google-calendar-watch-refresh:{user_id}:{watch_bucket}",
            300,
        ):
            watch_jobs_created += 1
        else:
            watch_duplicates_skipped += 1

    return {
        "connected_users": connected_users,
        "jobs_created": jobs_created,
        "duplicates_skipped": duplicates_skipped,
        "task_jobs_created": task_jobs_created,
        "task_duplicates_skipped": task_duplicates_skipped,
        "watch_jobs_created": watch_jobs_created,
        "watch_duplicates_skipped": watch_duplicates_skipped,
    }


def process_google_calendar_push_notification(
    db: Session,
    *,
    channel_id: str | None,
    resource_id: str | None,
    channel_token: str | None,
    message_number: str,
    resource_state: str,
    now: datetime | None = None,
) -> dict[str, str]:
    """
    Validate push headers and enqueue immediate reconciliation when authorized.

    Returns a short status payload for 202 responses.
    """
    if not channel_id or not resource_id or not channel_token:
        return {"status": "ignored", "reason": "missing_headers"}

    if _scheduling_v2_enabled():
        from app.db.models import CalendarBinding
        from app.services import calendar_binding_service

        bindings = (
            db.query(CalendarBinding)
            .join(Membership, Membership.user_id == CalendarBinding.user_id)
            .join(UserIntegration, UserIntegration.id == CalendarBinding.integration_id)
            .filter(
                CalendarBinding.is_active.is_(True),
                CalendarBinding.channel_id == channel_id,
                CalendarBinding.resource_id == resource_id,
                Membership.organization_id == CalendarBinding.organization_id,
                Membership.is_active.is_(True),
                UserIntegration.user_id == CalendarBinding.user_id,
                UserIntegration.integration_type == "google_calendar",
                UserIntegration.account_email == CalendarBinding.account_email,
            )
            .all()
        )
        if not bindings:
            return {"status": "ignored", "reason": "unknown_channel"}
        accepted = False
        for binding in bindings:
            if not calendar_service.verify_watch_channel_token(
                binding.channel_token_encrypted, channel_token
            ):
                continue
            # A push inside an already-queued five-minute window creates nothing.
            calendar_binding_service.enqueue_binding_sync(
                db,
                binding_id=binding.id,
                org_id=binding.organization_id,
                commit=True,
            )
            accepted = True
        return (
            {"status": "accepted"} if accepted else {"status": "ignored", "reason": "invalid_token"}
        )

    integration = (
        db.query(UserIntegration)
        .filter(
            UserIntegration.integration_type == "google_calendar",
            UserIntegration.google_calendar_channel_id == channel_id,
            UserIntegration.google_calendar_resource_id == resource_id,
        )
        .first()
    )
    if not integration:
        return {"status": "ignored", "reason": "unknown_channel"}

    if not calendar_service.verify_watch_channel_token(
        integration.google_calendar_channel_token_encrypted,
        channel_token,
    ):
        logger.warning(
            "Ignored Google Calendar push with invalid channel token user=%s channel=%s",
            integration.user_id,
            channel_id,
        )
        return {"status": "ignored", "reason": "invalid_token"}

    membership = (
        db.query(Membership)
        .filter(Membership.user_id == integration.user_id, Membership.is_active.is_(True))
        .first()
    )
    if not membership:
        return {"status": "ignored", "reason": "inactive_membership"}

    idempotency_key = f"google-calendar-push:{channel_id}:{message_number}"
    job_service.enqueue_job_if_absent(
        db,
        org_id=membership.organization_id,
        job_type=JobType.GOOGLE_CALENDAR_SYNC,
        payload={
            "user_id": str(integration.user_id),
            "source": "google_push",
            "resource_state": resource_state,
        },
        run_at=now or datetime.now(UTC),
        idempotency_key=idempotency_key,
        commit=True,
    )

    return {"status": "accepted"}
