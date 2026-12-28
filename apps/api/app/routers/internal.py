"""
Internal endpoints for scheduled/cron operations.

Protected by X-Internal-Secret header.
Call from external cron (Render/Railway/GH Actions).
"""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from app.core.config import settings
from app.core.security import verify_secret
from app.db.enums import (
    AlertSeverity,
    AlertType,
    ConfigStatus,
    IntegrationType,
    JobType,
)
from app.db.session import SessionLocal
from app.services import (
    alert_service,
    contact_reminder_service,
    google_calendar_sync_service,
    intelligent_suggestions_service,
    job_service,
    meta_admin_service,
    meta_oauth_service,
    meta_page_service,
    ops_service,
    org_service,
    task_service,
)

router = APIRouter(prefix="/internal/scheduled", tags=["internal"])


def verify_internal_secret(x_internal_secret: str = Header()):
    """Verify the internal secret header."""
    expected = (
        settings.INTERNAL_SECRET.get_secret_value()
        if hasattr(settings, "INTERNAL_SECRET")
        else None
    )
    if not expected:
        raise HTTPException(status_code=501, detail="INTERNAL_SECRET not configured")
    if not verify_secret(x_internal_secret, expected):
        raise HTTPException(status_code=403, detail="Invalid internal secret")


class TokenCheckResponse(BaseModel):
    pages_checked: int
    expiring_soon: int
    expired: int
    alerts_created: int
    oauth_connections_checked: int = 0
    oauth_expiring_soon: int = 0
    oauth_expired: int = 0
    oauth_alerts_created: int = 0


@router.post("/token-check", response_model=TokenCheckResponse)
def check_meta_tokens(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """
    Daily sweep for expiring/expired Meta tokens.

    Creates/updates alerts for:
    - META_TOKEN_EXPIRING: Token expires in < 7 days
    - META_TOKEN_EXPIRED: Token already expired
    """
    verify_internal_secret(x_internal_secret)

    now = datetime.now(UTC)
    expiry_threshold = now + timedelta(days=7)

    pages_checked = 0
    expiring_soon = 0
    expired = 0
    alerts_created = 0
    oauth_connections_checked = 0
    oauth_expiring_soon = 0
    oauth_expired = 0
    oauth_alerts_created = 0

    with SessionLocal() as db:
        # Get all active page mappings
        mappings = meta_page_service.list_active_mappings(db)

        for mapping in mappings:
            pages_checked += 1

            if not mapping.token_expires_at:
                continue

            # Handle naive datetime (make it timezone-aware assuming UTC)
            token_expires = mapping.token_expires_at
            if token_expires.tzinfo is None:
                token_expires = token_expires.replace(tzinfo=UTC)

            # Check if expired
            if token_expires < now:
                expired += 1

                # Update config status
                ops_service.update_config_status(
                    db=db,
                    org_id=mapping.organization_id,
                    integration_type=IntegrationType.META_LEADS,
                    config_status=ConfigStatus.EXPIRED_TOKEN,
                    integration_key=mapping.page_id,
                )

                # Create/update alert
                alert_service.create_or_update_alert(
                    db=db,
                    org_id=mapping.organization_id,
                    alert_type=AlertType.META_TOKEN_EXPIRED,
                    severity=AlertSeverity.CRITICAL,
                    title=f"Meta token expired for page {mapping.page_name or mapping.page_id}",
                    message=f"Token expired on {mapping.token_expires_at.strftime('%Y-%m-%d')}. Lead syncing is disabled.",
                    integration_key=mapping.page_id,
                )
                db.commit()
                alerts_created += 1

            # Check if expiring soon
            elif token_expires < expiry_threshold:
                expiring_soon += 1

                days_until = (token_expires - now).days

                # Update config status (degraded but not fully broken)
                health = ops_service.get_or_create_health(
                    db=db,
                    org_id=mapping.organization_id,
                    integration_type=IntegrationType.META_LEADS,
                    integration_key=mapping.page_id,
                )
                # Don't override if already in error state
                if health.status != "error":
                    health.status = "degraded"
                    db.commit()

                # Create/update alert
                alert_service.create_or_update_alert(
                    db=db,
                    org_id=mapping.organization_id,
                    alert_type=AlertType.META_TOKEN_EXPIRING,
                    severity=AlertSeverity.WARN,
                    title=f"Meta token expiring in {days_until} days",
                    message=f"Token for page {mapping.page_name or mapping.page_id} expires on {mapping.token_expires_at.strftime('%Y-%m-%d')}. Refresh to avoid disruption.",
                    integration_key=mapping.page_id,
                )
                db.commit()
                alerts_created += 1

        # Check OAuth connection tokens for expiry
        connections = meta_oauth_service.list_active_oauth_connections_any_org(db)

        for connection in connections:
            oauth_connections_checked += 1

            if not connection.token_expires_at:
                continue

            token_expires = connection.token_expires_at
            if token_expires.tzinfo is None:
                token_expires = token_expires.replace(tzinfo=UTC)

            connection_key = str(connection.id)
            user_label = connection.meta_user_name or connection.meta_user_id

            if token_expires < now:
                oauth_expired += 1

                ops_service.update_config_status(
                    db=db,
                    org_id=connection.organization_id,
                    integration_type=IntegrationType.META_LEADS,
                    config_status=ConfigStatus.EXPIRED_TOKEN,
                    integration_key=connection_key,
                )

                alert_service.create_or_update_alert(
                    db=db,
                    org_id=connection.organization_id,
                    alert_type=AlertType.META_TOKEN_EXPIRED,
                    severity=AlertSeverity.CRITICAL,
                    title=f"Meta OAuth token expired for {user_label}",
                    message=(
                        f"Token expired on {token_expires.strftime('%Y-%m-%d')}. "
                        "Reconnect to resume Meta sync."
                    ),
                    integration_key=connection_key,
                    details={"connection_id": connection_key},
                )
                db.commit()
                oauth_alerts_created += 1

            elif token_expires < expiry_threshold:
                oauth_expiring_soon += 1
                days_until = (token_expires - now).days

                health = ops_service.get_or_create_health(
                    db=db,
                    org_id=connection.organization_id,
                    integration_type=IntegrationType.META_LEADS,
                    integration_key=connection_key,
                )
                if health.status != "error":
                    health.status = "degraded"
                    db.commit()

                alert_service.create_or_update_alert(
                    db=db,
                    org_id=connection.organization_id,
                    alert_type=AlertType.META_TOKEN_EXPIRING,
                    severity=AlertSeverity.WARN,
                    title=f"Meta OAuth token expiring in {days_until} days",
                    message=(
                        f"Token for {user_label} expires on {token_expires.strftime('%Y-%m-%d')}. "
                        "Reconnect to avoid disruption."
                    ),
                    integration_key=connection_key,
                    details={"connection_id": connection_key},
                )
                db.commit()
                oauth_alerts_created += 1

    return TokenCheckResponse(
        pages_checked=pages_checked,
        expiring_soon=expiring_soon,
        expired=expired,
        alerts_created=alerts_created,
        oauth_connections_checked=oauth_connections_checked,
        oauth_expiring_soon=oauth_expiring_soon,
        oauth_expired=oauth_expired,
        oauth_alerts_created=oauth_alerts_created,
    )


class WorkflowSweepResponse(BaseModel):
    orgs_processed: int
    workflows_triggered: int


@router.post("/workflow-sweep", response_model=WorkflowSweepResponse)
def workflow_sweep(
    x_internal_secret: Annotated[str, "fastapi_param"] = Header(),
    sweep_type: str = "all",
):
    """
    Daily sweep for workflow automation triggers.

    Called by external cron (typically daily).
    Processes: scheduled, inactivity, task_due, task_overdue, appointment_time workflows.

    Args:
        sweep_type: 'all', 'scheduled', 'inactivity', 'task_due', 'task_overdue',
            'appointment_time'
    """
    verify_internal_secret(x_internal_secret)

    from app.db.enums import JobType
    from app.services import job_service

    orgs_processed = 0

    with SessionLocal() as db:
        # Get all organizations
        orgs = org_service.list_orgs(db)

        for org in orgs:
            # Schedule a sweep job for each org
            job_service.schedule_job(
                db=db,
                job_type=JobType.WORKFLOW_SWEEP,
                org_id=org.id,
                payload={
                    "org_id": str(org.id),
                    "sweep_type": sweep_type,
                },
            )
            orgs_processed += 1

        db.commit()

    return WorkflowSweepResponse(
        orgs_processed=orgs_processed,
        workflows_triggered=0,  # Actual count happens in worker
    )


class WorkflowApprovalExpiryResponse(BaseModel):
    orgs_processed: int
    jobs_created: int


@router.post("/workflow-approval-expiry", response_model=WorkflowApprovalExpiryResponse)
def workflow_approval_expiry(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """
    Schedule workflow approval expiry sweeps for all organizations.

    Called by external cron (every 5 minutes recommended).
    """
    verify_internal_secret(x_internal_secret)

    from app.services import job_service

    orgs_processed = 0
    jobs_created = 0

    with SessionLocal() as db:
        orgs = org_service.list_orgs(db)

        for org in orgs:
            job_service.schedule_job(
                db=db,
                job_type=JobType.WORKFLOW_APPROVAL_EXPIRY,
                org_id=org.id,
                payload={"org_id": str(org.id)},
            )
            orgs_processed += 1
            jobs_created += 1

        db.commit()

    return WorkflowApprovalExpiryResponse(
        orgs_processed=orgs_processed,
        jobs_created=jobs_created,
    )


class GoogleCalendarSyncScheduleResponse(BaseModel):
    connected_users: int
    jobs_created: int
    duplicates_skipped: int
    task_jobs_created: int
    task_duplicates_skipped: int
    watch_jobs_created: int
    watch_duplicates_skipped: int


@router.post("/google-calendar-sync", response_model=GoogleCalendarSyncScheduleResponse)
def google_calendar_sync_schedule(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """
    Schedule Google Calendar reconciliation jobs for all connected users.

    Called by external cron (every 5 minutes recommended).
    """
    verify_internal_secret(x_internal_secret)

    with SessionLocal() as db:
        counts = google_calendar_sync_service.schedule_google_calendar_sync_jobs(
            db=db,
            now=datetime.now(UTC),
        )

    return GoogleCalendarSyncScheduleResponse(
        connected_users=counts["connected_users"],
        jobs_created=counts["jobs_created"],
        duplicates_skipped=counts["duplicates_skipped"],
        task_jobs_created=counts["task_jobs_created"],
        task_duplicates_skipped=counts["task_duplicates_skipped"],
        watch_jobs_created=counts["watch_jobs_created"],
        watch_duplicates_skipped=counts["watch_duplicates_skipped"],
    )


class DataPurgeScheduleResponse(BaseModel):
    orgs_processed: int
    jobs_created: int


@router.post("/data-purge", response_model=DataPurgeScheduleResponse)
def data_purge_schedule(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """Schedule data purge jobs for all organizations."""
    verify_internal_secret(x_internal_secret)

    from app.services import compliance_service, job_service

    try:
        compliance_service.ensure_data_purge_enabled()
    except compliance_service.DataPurgeDisabledError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    orgs_processed = 0
    jobs_created = 0

    with SessionLocal() as db:
        orgs = org_service.list_orgs(db)
        for org in orgs:
            job_service.schedule_job(
                db=db,
                job_type=JobType.DATA_PURGE,
                org_id=org.id,
                payload={"org_id": str(org.id)},
            )
            orgs_processed += 1
            jobs_created += 1
        db.commit()

    return DataPurgeScheduleResponse(
        orgs_processed=orgs_processed,
        jobs_created=jobs_created,
    )


class TaskNotificationsResponse(BaseModel):
    tasks_due_soon: int
    tasks_overdue: int
    notifications_created: int


class ContactRemindersResponse(BaseModel):
    orgs_processed: int
    total_surrogates_checked: int
    total_notifications_created: int
    errors: list[dict]


class IntelligentSuggestionsSweepResponse(BaseModel):
    orgs_processed: int
    users_checked: int
    notifications_created: int
    errors: list[dict]


@router.post("/task-notifications", response_model=TaskNotificationsResponse)
def task_notifications_sweep(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """
    Daily sweep for task due/overdue notifications.

    Called by external cron (daily recommended).
    Creates one-time notifications for:
    - Tasks due tomorrow (TASK_DUE_SOON)
    - Overdue tasks (TASK_OVERDUE)

    Uses dedupe keys to ensure one-time notifications per task.
    """
    verify_internal_secret(x_internal_secret)

    from datetime import datetime
    from zoneinfo import ZoneInfo

    from app.services import notification_service

    tasks_due_soon = 0
    tasks_overdue = 0
    notifications_created = 0

    def task_subject_metadata(task) -> tuple[str | None, str | None, str | None]:
        surrogate = getattr(task, "surrogate", None) or getattr(task, "case", None)
        donor = getattr(task, "donor", None)
        if surrogate and getattr(surrogate, "organization_id", task.organization_id) != (
            task.organization_id
        ):
            surrogate = None
        if donor and getattr(donor, "organization_id", task.organization_id) != (
            task.organization_id
        ):
            donor = None
        return (
            surrogate.surrogate_number if surrogate else None,
            donor.donor_number if donor else None,
            donor.donor_type if donor else None,
        )

    with SessionLocal() as db:
        orgs = org_service.list_orgs(db)
        for org in orgs:
            tz_name = org.timezone or "UTC"
            try:
                org_tz = ZoneInfo(tz_name)
            except Exception:
                org_tz = ZoneInfo("UTC")

            today = datetime.now(org_tz).date()
            tomorrow = today + timedelta(days=1)

            # Find tasks due tomorrow (not completed)
            due_soon_tasks = task_service.list_user_tasks_due_on(
                db=db,
                org_id=org.id,
                due_date=tomorrow,
            )

            for task in due_soon_tasks:
                tasks_due_soon += 1
                surrogate_number, donor_number, donor_type = task_subject_metadata(task)
                notification_service.notify_task_due_soon(
                    db=db,
                    task_id=task.id,
                    task_title=task.title,
                    org_id=task.organization_id,
                    assignee_id=task.owner_id,
                    due_date=task.due_date.strftime("%Y-%m-%d"),
                    surrogate_number=surrogate_number,
                    donor_number=donor_number,
                    donor_type=donor_type,
                )
                notifications_created += 1

            # Find overdue tasks (not completed, due before today)
            overdue_tasks = task_service.list_user_tasks_overdue(
                db=db,
                org_id=org.id,
                today=today,
            )

            for task in overdue_tasks:
                tasks_overdue += 1
                surrogate_number, donor_number, donor_type = task_subject_metadata(task)
                notification_service.notify_task_overdue(
                    db=db,
                    task_id=task.id,
                    task_title=task.title,
                    org_id=task.organization_id,
                    assignee_id=task.owner_id,
                    due_date=task.due_date.strftime("%Y-%m-%d"),
                    surrogate_number=surrogate_number,
                    donor_number=donor_number,
                    donor_type=donor_type,
                )
                notifications_created += 1

    return TaskNotificationsResponse(
        tasks_due_soon=tasks_due_soon,
        tasks_overdue=tasks_overdue,
        notifications_created=notifications_created,
    )


@router.post("/contact-reminders", response_model=ContactRemindersResponse)
def contact_reminders_sweep(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """
    Daily sweep for contact reminder notifications.

    Called by external cron (daily recommended).
    Creates contact follow-up reminders for surrogate owners.
    """
    verify_internal_secret(x_internal_secret)

    with SessionLocal() as db:
        results = contact_reminder_service.process_contact_reminder_jobs(db)

    return ContactRemindersResponse(**results)


@router.post("/intelligent-suggestions", response_model=IntelligentSuggestionsSweepResponse)
def intelligent_suggestions_sweep(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """
    Daily sweep for intelligent suggestion digest notifications.

    Called by external cron (daily recommended).
    """
    verify_internal_secret(x_internal_secret)

    with SessionLocal() as db:
        results = intelligent_suggestions_service.process_daily_digest_for_all_orgs(db)

    return IntelligentSuggestionsSweepResponse(**results)


# =============================================================================
# Meta Sync Scheduled Jobs
# =============================================================================


class MetaHierarchySyncResponse(BaseModel):
    ad_accounts_processed: int
    jobs_created: int


@router.post("/meta-hierarchy-sync", response_model=MetaHierarchySyncResponse)
def meta_hierarchy_sync(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """
    Schedule Meta hierarchy sync jobs for all active ad accounts.

    Called by external cron (every 6-12 hours recommended).
    Syncs campaign/adset/ad hierarchy using delta sync (updated_time filter).
    """
    verify_internal_secret(x_internal_secret)

    ad_accounts_processed = 0
    jobs_created = 0

    with SessionLocal() as db:
        # Get all active ad accounts across all orgs
        ad_accounts = meta_admin_service.list_active_ad_accounts(db)

        for ad_account in ad_accounts:
            job_service.schedule_job(
                db=db,
                job_type=JobType.META_HIERARCHY_SYNC,
                org_id=ad_account.organization_id,
                payload={
                    "ad_account_id": str(ad_account.id),
                    "full_sync": False,  # Delta sync by default
                },
            )
            ad_accounts_processed += 1
            jobs_created += 1

        db.commit()

    return MetaHierarchySyncResponse(
        ad_accounts_processed=ad_accounts_processed,
        jobs_created=jobs_created,
    )


class MetaSpendSyncResponse(BaseModel):
    ad_accounts_processed: int
    jobs_created: int


@router.post("/meta-spend-sync", response_model=MetaSpendSyncResponse)
def meta_spend_sync(
    x_internal_secret: Annotated[str, "fastapi_param"] = Header(),
    sync_type: str = "daily",
):
    """
    Schedule Meta spend sync jobs for all active ad accounts.

    Called by external cron (daily recommended).

    Args:
        sync_type: 'daily' (yesterday + 7-day rolling), 'weekly' (90-day backfill),
                   'initial' (180-day backfill for new accounts)
    """
    verify_internal_secret(x_internal_secret)

    ad_accounts_processed = 0
    jobs_created = 0

    def _jitter_seconds_for_account(account_id) -> int:
        # Deterministic jitter to avoid bursty syncs (0-15 minutes)
        return int(account_id.int % 900)

    with SessionLocal() as db:
        ad_accounts = meta_admin_service.list_active_ad_accounts(db)

        for ad_account in ad_accounts:
            run_at = datetime.now(UTC) + timedelta(
                seconds=_jitter_seconds_for_account(ad_account.id)
            )
            job_service.schedule_job(
                db=db,
                job_type=JobType.META_SPEND_SYNC,
                org_id=ad_account.organization_id,
                payload={
                    "ad_account_id": str(ad_account.id),
                    "sync_type": sync_type,
                },
                run_at=run_at,
            )
            ad_accounts_processed += 1
            jobs_created += 1

        db.commit()

    return MetaSpendSyncResponse(
        ad_accounts_processed=ad_accounts_processed,
        jobs_created=jobs_created,
    )


class SubscriptionSweepResponse(BaseModel):
    extended_count: int


@router.post("/subscription-sweep", response_model=SubscriptionSweepResponse)
def subscription_sweep(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """
    Auto-extend expired subscriptions with auto_renew enabled.

    Called by external cron (daily recommended).
    Atomic and idempotent - safe to run multiple times.
    """
    verify_internal_secret(x_internal_secret)

    from sqlalchemy import text

    from app.services.platform_service import log_admin_action

    extended_count = 0

    with SessionLocal() as db:
        # Atomic update with RETURNING to avoid race conditions
        result = db.execute(
            text("""
                UPDATE organization_subscriptions
                SET current_period_end = current_period_end + INTERVAL '30 days',
                    updated_at = now()
                WHERE auto_renew = true
                  AND current_period_end < now()
                RETURNING id, organization_id
            """)
        )
        extended = result.fetchall()

        # Log each extension
        for row in extended:
            log_admin_action(
                db,
                actor_id=None,  # System action
                action="subscription.auto_extend",
                target_org_id=row.organization_id,
                metadata={"days": 30, "trigger": "scheduled"},
            )
            extended_count += 1

        db.commit()

    return SubscriptionSweepResponse(extended_count=extended_count)


class MetaFormsSyncResponse(BaseModel):
    pages_processed: int
    jobs_created: int


@router.post("/meta-forms-sync", response_model=MetaFormsSyncResponse)
def meta_forms_sync(x_internal_secret: Annotated[str, "fastapi_param"] = Header()):
    """
    Schedule Meta forms sync jobs for all active page mappings.

    Called by external cron (nightly/weekly recommended).
    Syncs form metadata with versioning (uses PAGE tokens, not ad account tokens).
    """
    verify_internal_secret(x_internal_secret)

    pages_processed = 0
    jobs_created = 0

    with SessionLocal() as db:
        # Get all active page mappings (forms sync uses page tokens)
        mappings = meta_page_service.list_active_mappings(db)

        # Group by org to create one job per org
        orgs_with_pages: dict = {}
        for mapping in mappings:
            org_id = mapping.organization_id
            if org_id not in orgs_with_pages:
                orgs_with_pages[org_id] = []
            orgs_with_pages[org_id].append(mapping.page_id)
            pages_processed += 1

        # Schedule one job per org (covers all pages in that org)
        for org_id, page_ids in orgs_with_pages.items():
            job_service.schedule_job(
                db=db,
                job_type=JobType.META_FORM_SYNC,
                org_id=org_id,
                payload={
                    "page_ids": page_ids,
                },
            )
            jobs_created += 1

        db.commit()

    return MetaFormsSyncResponse(
        pages_processed=pages_processed,
        jobs_created=jobs_created,
    )
