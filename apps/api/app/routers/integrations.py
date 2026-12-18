"""User integrations router.

Handles per-user OAuth flows for Gmail, Zoom, etc.
Each user connects their own accounts.
"""

import logging
import uuid
from datetime import UTC, datetime
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.async_utils import run_async
from app.core.config import settings
from app.core.deps import get_current_session, get_db, require_csrf_header
from app.core.rate_limit import limiter
from app.core.safe_errors import exception_summary
from app.core.security import (
    create_oauth_state_payload,
    generate_oauth_nonce,
    generate_oauth_state,
    parse_oauth_state_payload,
    verify_oauth_state,
)
from app.schemas.auth import UserSession
from app.services import oauth_service, org_service, user_service, zoom_service

router = APIRouter(prefix="/integrations", tags=["Integrations"])
logger = logging.getLogger(__name__)

OAUTH_STATE_MAX_AGE = 300  # 5 minutes
OAUTH_STATE_COOKIE_PREFIX = "integration_oauth_state_"
OAUTH_STATE_COOKIE_PATH = "/integrations"


def _oauth_cookie_name(integration_type: str) -> str:
    return f"{OAUTH_STATE_COOKIE_PREFIX}{integration_type}"


# ============================================================================
# Models
# ============================================================================


class IntegrationStatus(BaseModel):
    """Status of a user's integration."""

    integration_type: str
    connected: bool
    account_email: str | None = None
    expires_at: str | None = None
    last_sync_at: str | None = None


class IntegrationListResponse(BaseModel):
    """List of user's integrations."""

    integrations: list[IntegrationStatus]


# ============================================================================
# List Integrations
# ============================================================================


@router.get("/", response_model=IntegrationListResponse)
def list_integrations(
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> IntegrationListResponse:
    """List user's connected integrations."""
    integrations = oauth_service.get_user_integrations(db, session.user_id)

    return IntegrationListResponse(
        integrations=[
            IntegrationStatus(
                integration_type=i.integration_type,
                connected=True,
                account_email=i.account_email,
                expires_at=i.token_expires_at.isoformat() if i.token_expires_at else None,
                last_sync_at=i.updated_at.isoformat() if i.updated_at else None,
            )
            for i in integrations
        ]
    )


@router.delete("/{integration_type}", dependencies=[Depends(require_csrf_header)])
def disconnect_integration(
    integration_type: str,
    request: Request,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> dict[str, object]:
    """Disconnect an integration."""
    from app.db.enums import AuditEventType
    from app.services import audit_service, calendar_service, permission_service

    integration = oauth_service.get_user_integration(db, session.user_id, integration_type)
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Integration '{integration_type}' not found",
        )

    # Best-effort channel cleanup before deleting integration credentials.
    if integration_type == "google_calendar":
        try:
            permission_service.assert_google_donor_tasks_disconnectable(
                db,
                session.user_id,
            )
        except ValueError as exc:
            db.rollback()
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        try:
            run_async(
                calendar_service.stop_google_calendar_watch(
                    db=db,
                    user_id=session.user_id,
                    calendar_id="primary",
                ),
                timeout=20,
            )
        except Exception:
            logger.warning(
                "Google Calendar watch cleanup failed for user=%s org=%s",
                session.user_id,
                session.org_id,
            )
        # Watch cleanup commits its metadata update. Reacquire the global fence
        # so donor-task sync cannot create work between that commit and the
        # user-global credential deletion below.
        try:
            permission_service.assert_google_donor_tasks_disconnectable(
                db,
                session.user_id,
            )
        except ValueError as exc:
            db.rollback()
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    deleted = oauth_service.delete_integration(db, session.user_id, integration_type)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Integration '{integration_type}' not found",
        )

    audit_service.log_event(
        db=db,
        org_id=session.org_id,
        event_type=AuditEventType.INTEGRATION_DISCONNECTED,
        actor_user_id=session.user_id,
        target_type="user_integration",
        target_id=integration.id,
        details={"integration_type": integration_type},
        request=request,
    )
    db.commit()
    return {"success": True, "message": f"{integration_type} disconnected"}


# ============================================================================
# Gmail OAuth
# ============================================================================


@router.get("/gmail/connect")
@limiter.limit(f"{settings.RATE_LIMIT_AUTH}/minute")
def gmail_connect(
    request: Request,
    response: Response,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> dict[str, str]:
    """Get Gmail OAuth authorization URL.

    Frontend should redirect user to this URL.
    """
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gmail integration not configured. Set GOOGLE_CLIENT_ID.",
        )

    state = generate_oauth_state()
    nonce = generate_oauth_nonce()
    user_agent = request.headers.get("user-agent", "")
    state_payload = create_oauth_state_payload(state, nonce, user_agent)

    response.set_cookie(
        key=_oauth_cookie_name("gmail"),
        value=state_payload,
        max_age=OAUTH_STATE_MAX_AGE,
        httponly=True,
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        path=OAUTH_STATE_COOKIE_PATH,
    )

    redirect_uri = settings.GMAIL_REDIRECT_URI
    auth_url = oauth_service.get_gmail_auth_url(redirect_uri, state)

    return {"auth_url": auth_url}


@router.get("/gmail/callback")
@limiter.limit(f"{settings.RATE_LIMIT_AUTH}/minute")
async def gmail_callback(
    request: Request,
    code: str,
    state: str,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> RedirectResponse:
    """Handle Gmail OAuth callback."""
    org = org_service.get_org_by_id(db, session.org_id)
    base_url = org_service.get_org_portal_base_url(org)
    cookie_name = _oauth_cookie_name("gmail")
    error_response = RedirectResponse(
        f"{base_url}/settings/integrations?error=invalid_state",
        status_code=302,
    )
    error_response.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)

    state_cookie = request.cookies.get(cookie_name)
    if not state_cookie:
        return error_response

    try:
        stored_payload = parse_oauth_state_payload(state_cookie)
    except Exception as e:
        logger.warning(
            f"Gmail OAuth state parse failed for user={session.user_id} org={session.org_id}: {e}"
        )
        return error_response

    user_agent = request.headers.get("user-agent", "")
    valid, _ = verify_oauth_state(stored_payload, state, user_agent)
    if not valid:
        return error_response

    try:
        # Exchange code for tokens
        redirect_uri = settings.GMAIL_REDIRECT_URI
        tokens = await oauth_service.exchange_gmail_code(code, redirect_uri)
        granted_scopes = [
            scope.strip() for scope in str(tokens.get("scope", "")).split(" ") if scope.strip()
        ] or None

        # Get user info
        user_info = await oauth_service.get_gmail_user_info(tokens["access_token"])

        # Save integration
        oauth_service.save_integration(
            db,
            session.user_id,
            "gmail",
            access_token=tokens["access_token"],
            refresh_token=tokens.get("refresh_token"),
            expires_in=tokens.get("expires_in"),
            account_email=user_info.get("email"),
            granted_scopes=granted_scopes,
        )

        # Audit log (no secrets)
        from app.db.enums import AuditEventType
        from app.services import audit_service

        integration = oauth_service.get_user_integration(db, session.user_id, "gmail")
        audit_service.log_event(
            db=db,
            org_id=session.org_id,
            event_type=AuditEventType.INTEGRATION_CONNECTED,
            actor_user_id=session.user_id,
            target_type="user_integration",
            target_id=integration.id if integration else None,
            details={
                "integration_type": "gmail",
                "account_email": audit_service.hash_email(user_info.get("email", "") or ""),
            },
            request=request,
        )
        db.commit()

        success = RedirectResponse(
            f"{base_url}/settings/integrations?success=gmail",
            status_code=302,
        )
        success.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return success
    except Exception as e:
        logger.error(
            "Gmail OAuth callback failed for user=%s org=%s: %s",
            session.user_id,
            session.org_id,
            exception_summary(e),
        )
        error = RedirectResponse(
            f"{base_url}/settings/integrations?error=gmail_failed",
            status_code=302,
        )
        error.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return error


@router.get("/gmail/status")
def gmail_connection_status(
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> dict[str, object]:
    """Check if current user has Gmail connected."""
    integration = oauth_service.get_user_integration(db, session.user_id, "gmail")
    scopes = integration.granted_scopes if integration else []
    scope_set = {scope for scope in scopes if isinstance(scope, str)}
    inbound_ready = (
        "https://www.googleapis.com/auth/gmail.readonly" in scope_set
        or "https://www.googleapis.com/auth/gmail.modify" in scope_set
    )

    return {
        "connected": integration is not None,
        "account_email": integration.account_email if integration else None,
        "expires_at": integration.token_expires_at.isoformat()
        if integration and integration.token_expires_at
        else None,
        "granted_scopes": scopes,
        "inbound_ready": inbound_ready if integration else False,
    }


# ============================================================================
# Google Calendar OAuth
# ============================================================================


@router.get("/google-calendar/connect")
@limiter.limit(f"{settings.RATE_LIMIT_AUTH}/minute")
def google_calendar_connect(
    request: Request,
    response: Response,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> dict[str, str]:
    """Get Google Calendar OAuth authorization URL."""
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Calendar integration not configured. Set GOOGLE_CLIENT_ID.",
        )

    state = generate_oauth_state()
    nonce = generate_oauth_nonce()
    user_agent = request.headers.get("user-agent", "")
    state_payload = create_oauth_state_payload(state, nonce, user_agent)

    response.set_cookie(
        key=_oauth_cookie_name("google_calendar"),
        value=state_payload,
        max_age=OAUTH_STATE_MAX_AGE,
        httponly=True,
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        path=OAUTH_STATE_COOKIE_PATH,
    )

    redirect_uri = settings.GOOGLE_CALENDAR_REDIRECT_URI
    auth_url = oauth_service.get_google_calendar_auth_url(redirect_uri, state)
    return {"auth_url": auth_url}


@router.get("/google-calendar/callback")
@limiter.limit(f"{settings.RATE_LIMIT_AUTH}/minute")
async def google_calendar_callback(
    request: Request,
    code: str,
    state: str,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> RedirectResponse:
    """Google Calendar OAuth callback."""
    org = org_service.get_org_by_id(db, session.org_id)
    base_url = org_service.get_org_portal_base_url(org)

    cookie_name = _oauth_cookie_name("google_calendar")
    cookie_value = request.cookies.get(cookie_name)
    if not cookie_value:
        error = RedirectResponse(
            f"{base_url}/settings/integrations?error=invalid_state",
            status_code=302,
        )
        error.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return error

    try:
        payload = parse_oauth_state_payload(cookie_value)
        valid, _ = verify_oauth_state(payload, state, request.headers.get("user-agent", ""))
        if not valid:
            raise ValueError("Invalid OAuth state")

        tokens = await oauth_service.exchange_google_calendar_code(
            code, settings.GOOGLE_CALENDAR_REDIRECT_URI
        )
        granted_scopes = [
            scope.strip() for scope in str(tokens.get("scope", "")).split(" ") if scope.strip()
        ] or None
        user_info = await oauth_service.get_google_calendar_user_info(tokens["access_token"])

        oauth_service.save_integration(
            db,
            user_id=session.user_id,
            integration_type="google_calendar",
            access_token=tokens["access_token"],
            refresh_token=tokens.get("refresh_token"),
            expires_in=tokens.get("expires_in"),
            account_email=user_info.get("email"),
            granted_scopes=granted_scopes,
        )

        # Best-effort push-channel registration + initial reconciliation.
        from app.services import (
            appointment_integrations,
            calendar_service,
            google_tasks_sync_service,
        )

        try:
            await calendar_service.ensure_google_calendar_watch(
                db=db,
                user_id=session.user_id,
                calendar_id="primary",
            )
        except Exception as exc:
            logger.error(
                "Google Calendar watch registration failed for user=%s org=%s: %s",
                session.user_id,
                session.org_id,
                exception_summary(exc),
            )

        # Initial one-shot import so users see existing Google events/tasks immediately
        # after connecting, even before scheduler/webhook cycles run.
        try:
            appointment_changes = (
                await appointment_integrations.sync_manual_google_events_for_appointments_async(
                    db=db,
                    user_id=session.user_id,
                    org_id=session.org_id,
                )
            )
            task_changes = await google_tasks_sync_service.sync_google_tasks_for_user_async(
                db=db,
                user_id=session.user_id,
                org_id=session.org_id,
            )
            if appointment_changes or task_changes:
                db.commit()
        except Exception as exc:
            logger.error(
                "Initial Google reconciliation failed for user=%s org=%s: %s",
                session.user_id,
                session.org_id,
                exception_summary(exc),
            )

        # Audit log (no secrets)
        from app.db.enums import AuditEventType
        from app.services import audit_service

        integration = oauth_service.get_user_integration(db, session.user_id, "google_calendar")
        audit_service.log_event(
            db=db,
            org_id=session.org_id,
            event_type=AuditEventType.INTEGRATION_CONNECTED,
            actor_user_id=session.user_id,
            target_type="user_integration",
            target_id=integration.id if integration else None,
            details={
                "integration_type": "google_calendar",
                "account_email": audit_service.hash_email(user_info.get("email", "") or ""),
            },
            request=request,
        )
        db.commit()

        success = RedirectResponse(
            f"{base_url}/settings/integrations?success=google_calendar",
            status_code=302,
        )
        success.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return success
    except Exception as e:
        logger.error(
            "Google Calendar OAuth callback failed for user=%s org=%s: %s",
            session.user_id,
            session.org_id,
            exception_summary(e),
        )
        error = RedirectResponse(
            f"{base_url}/settings/integrations?error=google_calendar_failed",
            status_code=302,
        )
        error.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return error


class GoogleCalendarStatusResponse(BaseModel):
    connected: bool
    account_email: str | None = None
    expires_at: str | None = None
    tasks_accessible: bool = False
    tasks_error: str | None = None
    last_sync_at: str | None = None


class GoogleCalendarSyncResponse(BaseModel):
    connected: bool
    outbound_backfilled: int
    appointment_changes: int
    task_changes: int
    calendars_queued: int = 0
    last_sync_at: str | None = None
    warnings: list[str] = []


@router.get("/google-calendar/status", response_model=GoogleCalendarStatusResponse)
def google_calendar_connection_status(
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> GoogleCalendarStatusResponse:
    """Check if current user has Google Calendar connected."""
    integration = oauth_service.get_user_integration(db, session.user_id, "google_calendar")
    tasks_accessible = False
    tasks_error = "not_connected"
    if integration:
        from app.services import google_tasks_sync_service

        tasks_accessible, tasks_error = google_tasks_sync_service.check_google_tasks_access(
            db,
            session.user_id,
        )

    last_sync_at = integration.updated_at if integration and integration.updated_at else None
    if integration and getattr(settings, "SCHEDULING_V2_ENABLED", False):
        from app.services import calendar_binding_service

        last_sync_at = calendar_binding_service.get_active_bindings_last_sync_at(
            db,
            org_id=session.org_id,
            user_id=session.user_id,
        )

    return GoogleCalendarStatusResponse(
        connected=integration is not None,
        account_email=integration.account_email if integration else None,
        expires_at=integration.token_expires_at.isoformat()
        if integration and integration.token_expires_at
        else None,
        tasks_accessible=tasks_accessible,
        tasks_error=tasks_error,
        last_sync_at=last_sync_at.isoformat() if last_sync_at else None,
    )


@router.post(
    "/google-calendar/sync",
    response_model=GoogleCalendarSyncResponse,
    dependencies=[Depends(require_csrf_header)],
)
async def sync_google_calendar_now(
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> GoogleCalendarSyncResponse:
    """
    Manually run Google Calendar/Tasks reconciliation for the current user.

    This lets staff verify sync health immediately from the integrations page.
    """
    integration = oauth_service.get_user_integration(db, session.user_id, "google_calendar")
    if not integration:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google Calendar not connected.",
        )

    if getattr(settings, "SCHEDULING_V2_ENABLED", False):
        from app.services import calendar_binding_service, google_tasks_sync_service

        warnings: list[str] = []
        active_bindings = 0
        queued = 0
        try:
            for binding in calendar_binding_service.list_bindings(
                db, org_id=session.org_id, user_id=session.user_id
            ):
                if binding.is_active:
                    active_bindings += 1
                    # None means this binding's five-minute window is already queued.
                    job = calendar_binding_service.enqueue_binding_sync(
                        db,
                        binding_id=binding.id,
                        org_id=session.org_id,
                        commit=False,
                    )
                    if job is not None:
                        queued += 1
            if not active_bindings:
                warnings.append("no_calendar_bindings")
            db.commit()
        except Exception as exc:
            db.rollback()
            warnings.append("calendar_reconciliation_queue_failed")
            logger.error(
                "Google Calendar v2 sync queue failed user=%s org=%s: %s",
                session.user_id,
                session.org_id,
                exception_summary(exc),
            )

        try:
            task_changes = await google_tasks_sync_service.sync_google_tasks_for_user_async(
                db=db,
                user_id=session.user_id,
                org_id=session.org_id,
            )
        except Exception:
            task_changes = 0
            warnings.append("task_reconciliation_failed")

        last_sync_at = calendar_binding_service.get_active_bindings_last_sync_at(
            db,
            org_id=session.org_id,
            user_id=session.user_id,
        )
        return GoogleCalendarSyncResponse(
            connected=True,
            outbound_backfilled=0,
            appointment_changes=0,
            task_changes=task_changes,
            calendars_queued=queued,
            last_sync_at=last_sync_at.isoformat() if last_sync_at else None,
            warnings=warnings,
        )

    from app.services import (
        appointment_integrations,
        calendar_service,
        google_tasks_sync_service,
    )

    warnings: list[str] = []

    try:
        await calendar_service.ensure_google_calendar_watch(
            db=db,
            user_id=session.user_id,
            calendar_id="primary",
        )
    except Exception as exc:
        warnings.append("watch_registration_failed")
        logger.error(
            "Google Calendar watch ensure failed during manual sync user=%s org=%s: %s",
            session.user_id,
            session.org_id,
            exception_summary(exc),
        )

    try:
        outbound_backfilled = appointment_integrations.backfill_confirmed_appointments_to_google(
            db=db,
            user_id=session.user_id,
            org_id=session.org_id,
        )
    except Exception as exc:
        outbound_backfilled = 0
        warnings.append("outbound_backfill_failed")
        logger.error(
            "Google Calendar outbound backfill failed user=%s org=%s: %s",
            session.user_id,
            session.org_id,
            exception_summary(exc),
        )

    try:
        appointment_changes = (
            await appointment_integrations.sync_manual_google_events_for_appointments_async(
                db=db,
                user_id=session.user_id,
                org_id=session.org_id,
            )
        )
    except Exception as exc:
        appointment_changes = 0
        warnings.append("calendar_reconciliation_failed")
        logger.error(
            "Google Calendar appointment sync failed user=%s org=%s: %s",
            session.user_id,
            session.org_id,
            exception_summary(exc),
        )

    try:
        task_changes = await google_tasks_sync_service.sync_google_tasks_for_user_async(
            db=db,
            user_id=session.user_id,
            org_id=session.org_id,
        )
    except Exception as exc:
        task_changes = 0
        warnings.append("task_reconciliation_failed")
        logger.error(
            "Google Tasks sync failed user=%s org=%s: %s",
            session.user_id,
            session.org_id,
            exception_summary(exc),
        )

    integration.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(integration)

    return GoogleCalendarSyncResponse(
        connected=True,
        outbound_backfilled=outbound_backfilled,
        appointment_changes=appointment_changes,
        task_changes=task_changes,
        last_sync_at=integration.updated_at.isoformat(),
        warnings=warnings,
    )


# ============================================================================
# Google Cloud OAuth (Vertex AI setup)
# ============================================================================


@router.get("/gcp/connect")
@limiter.limit(f"{settings.RATE_LIMIT_AUTH}/minute")
def gcp_connect(
    request: Request,
    response: Response,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> dict[str, str]:
    """Get Google Cloud OAuth authorization URL."""
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google Cloud integration not configured. Set GOOGLE_CLIENT_ID.",
        )

    state = generate_oauth_state()
    nonce = generate_oauth_nonce()
    user_agent = request.headers.get("user-agent", "")
    state_payload = create_oauth_state_payload(state, nonce, user_agent)

    response.set_cookie(
        key=_oauth_cookie_name("gcp"),
        value=state_payload,
        max_age=OAUTH_STATE_MAX_AGE,
        httponly=True,
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        path=OAUTH_STATE_COOKIE_PATH,
    )

    redirect_uri = settings.GCP_REDIRECT_URI
    auth_url = oauth_service.get_gcp_auth_url(redirect_uri, state)
    return {"auth_url": auth_url}


@router.get("/gcp/callback")
@limiter.limit(f"{settings.RATE_LIMIT_AUTH}/minute")
async def gcp_callback(
    request: Request,
    code: str,
    state: str,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> RedirectResponse:
    """Google Cloud OAuth callback."""
    org = org_service.get_org_by_id(db, session.org_id)
    base_url = org_service.get_org_portal_base_url(org)

    cookie_name = _oauth_cookie_name("gcp")
    cookie_value = request.cookies.get(cookie_name)
    if not cookie_value:
        error = RedirectResponse(
            f"{base_url}/settings/integrations?error=invalid_state",
            status_code=302,
        )
        error.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return error

    try:
        payload = parse_oauth_state_payload(cookie_value)
        valid, _ = verify_oauth_state(payload, state, request.headers.get("user-agent", ""))
        if not valid:
            raise ValueError("Invalid OAuth state")

        tokens = await oauth_service.exchange_gcp_code(code, settings.GCP_REDIRECT_URI)
        user_info = await oauth_service.get_gcp_user_info(tokens["access_token"])

        oauth_service.save_integration(
            db,
            user_id=session.user_id,
            integration_type="gcp",
            access_token=tokens["access_token"],
            refresh_token=tokens.get("refresh_token"),
            expires_in=tokens.get("expires_in"),
            account_email=user_info.get("email"),
        )

        from app.db.enums import AuditEventType
        from app.services import audit_service

        integration = oauth_service.get_user_integration(db, session.user_id, "gcp")
        audit_service.log_event(
            db=db,
            org_id=session.org_id,
            event_type=AuditEventType.INTEGRATION_CONNECTED,
            actor_user_id=session.user_id,
            target_type="user_integration",
            target_id=integration.id if integration else None,
            details={
                "integration_type": "gcp",
                "account_email": audit_service.hash_email(user_info.get("email", "") or ""),
            },
            request=request,
        )
        db.commit()

        success = RedirectResponse(
            f"{base_url}/settings/integrations?success=gcp",
            status_code=302,
        )
        success.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return success
    except Exception as e:
        logger.error(
            "GCP OAuth callback failed for user=%s org=%s: %s",
            session.user_id,
            session.org_id,
            exception_summary(e),
        )
        error = RedirectResponse(
            f"{base_url}/settings/integrations?error=gcp_failed",
            status_code=302,
        )
        error.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return error


# ============================================================================
# Google Calendar Events
# ============================================================================


class GoogleCalendarEventRead(BaseModel):
    """A Google Calendar event for display."""

    id: str
    calendar_id: str | None = None
    summary: str
    start: str  # ISO datetime
    end: str  # ISO datetime
    html_link: str
    is_all_day: bool = False
    source: str = "google"


class GoogleCalendarEventsResponse(BaseModel):
    """Calendar events response with connection state."""

    connected: bool
    events: list[GoogleCalendarEventRead]
    error: str | None = None
    complete: bool = True


@router.get(
    "/google/calendar/events",
    response_model=GoogleCalendarEventsResponse,
)
async def get_google_calendar_events(
    date_start: str,  # ISO date (YYYY-MM-DD)
    date_end: str,  # ISO date (YYYY-MM-DD)
    timezone: str | None = None,  # Optional: client timezone (e.g., "America/New_York")
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> GoogleCalendarEventsResponse:
    """
    Get user's Google Calendar events for a date range.

    Returns empty list if Google is not connected (no error).
    Events are fetched across visible calendars on the connected account.

    Query params:
    - date_start: Start date (ISO format YYYY-MM-DD)
    - date_end: End date (ISO format YYYY-MM-DD)
    - timezone: Optional client timezone (e.g., "America/New_York") for accurate day boundaries
    """
    from datetime import datetime as dt
    from datetime import time as tm
    from zoneinfo import ZoneInfo

    from app.services import calendar_service

    # Parse dates
    try:
        start_date = dt.fromisoformat(date_start)
        end_date = dt.fromisoformat(date_end)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date format. Use YYYY-MM-DD.",
        )

    # Validate date range
    if end_date < start_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="date_end must be greater than or equal to date_start.",
        )

    # Determine timezone for day boundaries (default to Pacific like rest of app)
    try:
        client_tz = ZoneInfo(timezone) if timezone else ZoneInfo("America/Los_Angeles")
    except Exception:
        # Invalid timezone, fall back to Pacific
        client_tz = ZoneInfo("America/Los_Angeles")

    # Convert to datetime with timezone (start of day to end of day in client TZ)
    # Then convert to UTC for the API call
    time_min = dt.combine(start_date.date(), tm.min, tzinfo=client_tz)
    time_max = dt.combine(end_date.date(), tm(23, 59, 59, 999999), tzinfo=client_tz)

    if getattr(settings, "SCHEDULING_V2_ENABLED", False):
        from app.services import calendar_binding_service

        connected, projections = calendar_binding_service.list_visible_projection_events(
            db,
            org_id=session.org_id,
            user_id=session.user_id,
            start=time_min,
            end=time_max,
        )
        return GoogleCalendarEventsResponse(
            connected=connected,
            events=[
                GoogleCalendarEventRead(
                    id=event["id"],
                    calendar_id=event["calendar_id"],
                    summary=event["summary"],
                    start=event["start"].isoformat(),
                    end=event["end"].isoformat(),
                    html_link=event["html_link"],
                    is_all_day=event["is_all_day"],
                    source="google",
                )
                for event in projections
            ],
            complete=True,
        )

    # Fetch events across visible calendars - returns empty list if not connected
    result = await calendar_service.get_user_calendar_events_across_calendars(
        db=db,
        user_id=session.user_id,
        time_min=time_min,
        time_max=time_max,
    )
    events = [
        GoogleCalendarEventRead(
            id=e["id"],
            calendar_id=None,
            summary=e["summary"],
            start=e["start"].isoformat(),
            end=e["end"].isoformat(),
            html_link=e["html_link"],
            is_all_day=e["is_all_day"],
            source="google",
        )
        for e in result["events"]
    ]

    return GoogleCalendarEventsResponse(
        connected=result["connected"],
        events=events,
        error=result["error"],
        complete=result.get("complete", True),
    )


# ============================================================================
# Zoom OAuth
# ============================================================================


@router.get("/zoom/connect")
@limiter.limit(f"{settings.RATE_LIMIT_AUTH}/minute")
def zoom_connect(
    request: Request,
    response: Response,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> dict[str, str]:
    """Get Zoom OAuth authorization URL."""
    if not settings.ZOOM_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Zoom integration not configured. Set ZOOM_CLIENT_ID.",
        )

    state = generate_oauth_state()
    nonce = generate_oauth_nonce()
    user_agent = request.headers.get("user-agent", "")
    state_payload = create_oauth_state_payload(state, nonce, user_agent)

    response.set_cookie(
        key=_oauth_cookie_name("zoom"),
        value=state_payload,
        max_age=OAUTH_STATE_MAX_AGE,
        httponly=True,
        samesite=settings.cookie_samesite,
        secure=settings.cookie_secure,
        path=OAUTH_STATE_COOKIE_PATH,
    )

    redirect_uri = settings.ZOOM_REDIRECT_URI
    auth_url = oauth_service.get_zoom_auth_url(redirect_uri, state)

    return {"auth_url": auth_url}


@router.get("/zoom/callback")
@limiter.limit(f"{settings.RATE_LIMIT_AUTH}/minute")
async def zoom_callback(
    request: Request,
    code: str,
    state: str,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> RedirectResponse:
    """Handle Zoom OAuth callback."""
    org = org_service.get_org_by_id(db, session.org_id)
    base_url = org_service.get_org_portal_base_url(org)
    cookie_name = _oauth_cookie_name("zoom")
    error_response = RedirectResponse(
        f"{base_url}/settings/integrations?error=invalid_state",
        status_code=302,
    )
    error_response.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)

    state_cookie = request.cookies.get(cookie_name)
    if not state_cookie:
        return error_response

    try:
        stored_payload = parse_oauth_state_payload(state_cookie)
    except Exception as e:
        logger.warning(
            f"Zoom OAuth state parse failed for user={session.user_id} org={session.org_id}: {e}"
        )
        return error_response

    user_agent = request.headers.get("user-agent", "")
    valid, _ = verify_oauth_state(stored_payload, state, user_agent)
    if not valid:
        return error_response

    try:
        # Exchange code for tokens
        redirect_uri = settings.ZOOM_REDIRECT_URI
        tokens = await oauth_service.exchange_zoom_code(code, redirect_uri)

        # Get user info
        user_info = await oauth_service.get_zoom_user_info(tokens["access_token"])

        # Save integration
        oauth_service.save_integration(
            db,
            session.user_id,
            "zoom",
            access_token=tokens["access_token"],
            refresh_token=tokens.get("refresh_token"),
            expires_in=tokens.get("expires_in"),
            account_email=user_info.get("email"),
        )

        # Audit log (no secrets)
        from app.db.enums import AuditEventType
        from app.services import audit_service

        integration = oauth_service.get_user_integration(db, session.user_id, "zoom")
        audit_service.log_event(
            db=db,
            org_id=session.org_id,
            event_type=AuditEventType.INTEGRATION_CONNECTED,
            actor_user_id=session.user_id,
            target_type="user_integration",
            target_id=integration.id if integration else None,
            details={
                "integration_type": "zoom",
                "account_email": audit_service.hash_email(user_info.get("email", "") or ""),
            },
            request=request,
        )
        db.commit()

        success = RedirectResponse(
            f"{base_url}/settings/integrations?success=zoom",
            status_code=302,
        )
        success.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return success
    except Exception as e:
        logger.error(
            "Zoom OAuth callback failed for user=%s org=%s: %s",
            session.user_id,
            session.org_id,
            exception_summary(e),
        )
        error = RedirectResponse(
            f"{base_url}/settings/integrations?error=zoom_failed",
            status_code=302,
        )
        error.delete_cookie(cookie_name, path=OAUTH_STATE_COOKIE_PATH)
        return error


# ============================================================================
# Zoom Meetings
# ============================================================================


class CreateMeetingRequest(BaseModel):
    """Request to create a Zoom meeting."""

    entity_type: str  # "surrogate" or "intended_parent"
    entity_id: uuid.UUID
    topic: str
    start_time: str | None = None  # ISO format datetime
    timezone: str | None = None  # IANA timezone name (e.g. "America/Los_Angeles")
    duration: int = 30  # minutes
    contact_name: str | None = None
    idempotency_key: str | None = None


class CreateMeetingResponse(BaseModel):
    """Response from creating a Zoom meeting."""

    join_url: str
    start_url: str
    meeting_id: int
    password: str | None = None
    note_id: str | None = None
    task_id: str | None = None


@router.post(
    "/zoom/meetings",
    response_model=CreateMeetingResponse,
    dependencies=[Depends(require_csrf_header)],
)
async def create_zoom_meeting(
    request: CreateMeetingRequest,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> CreateMeetingResponse:
    """Create a Zoom meeting for a surrogate or intended parent.

    Automatically:
    - Creates meeting via Zoom API
    - Adds note to the entity with meeting link
    - Creates a meeting task
    """
    from datetime import datetime as dt

    from app.core.surrogate_access import check_surrogate_access
    from app.db.enums import EntityType
    from app.services import ip_service, surrogate_service, zoom_service

    # Parse entity type
    if request.entity_type == "surrogate":
        entity_type = EntityType.SURROGATE
    elif request.entity_type == "intended_parent":
        entity_type = EntityType.INTENDED_PARENT
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid entity_type: {request.entity_type}. Must be 'surrogate' or 'intended_parent'.",
        )

    # Parse start time
    start_time = None
    if request.start_time:
        try:
            start_time = dt.fromisoformat(request.start_time.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid start_time format. Use ISO format (e.g., 2024-01-15T10:00:00).",
            )

    timezone_name = request.timezone or "UTC"

    # Validate entity exists and user has access (prevents cross-tenant/task leakage)
    scoped_access = zoom_service.authorize_meeting_creation(
        db,
        session,
        request.entity_type,
        request.entity_id,
        idempotency_key=request.idempotency_key,
    )
    if not scoped_access and entity_type == EntityType.SURROGATE:
        surrogate = surrogate_service.get_surrogate(db, session.org_id, request.entity_id)
        if not surrogate:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Surrogate not found")
        check_surrogate_access(
            surrogate, session.role, session.user_id, db=db, org_id=session.org_id
        )
    elif not scoped_access:
        ip = ip_service.get_intended_parent(db, request.entity_id, session.org_id)
        if not ip:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Intended parent not found",
            )

    # Check user has Zoom connected
    if not zoom_service.check_user_has_zoom(db, session.user_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Zoom not connected. Please connect Zoom in Settings → Integrations.",
        )

    try:
        result = await zoom_service.schedule_zoom_meeting(
            db=db,
            user_id=session.user_id,
            org_id=session.org_id,
            entity_type=entity_type,
            entity_id=request.entity_id,
            topic=request.topic,
            start_time=start_time,
            timezone_name=timezone_name,
            duration=request.duration,
            contact_name=request.contact_name,
            idempotency_key=request.idempotency_key,
        )

        return CreateMeetingResponse(
            join_url=result.meeting.join_url,
            start_url=result.meeting.start_url,
            meeting_id=result.meeting.id,
            password=result.meeting.password,
            note_id=str(result.note_id) if result.note_id else None,
            task_id=str(result.task_id) if result.task_id else None,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except httpx.HTTPStatusError as e:
        logger.error("Zoom API error: %s", exception_summary(e))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Zoom API error. Please try again or reconnect Zoom.",
        )
    except httpx.RequestError as e:
        logger.error("Zoom API request failed: %s", exception_summary(e))
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Zoom API request failed. Please try again later.",
        )


@router.get("/zoom/status")
def zoom_connection_status(
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> dict[str, object]:
    """Check if current user has Zoom connected."""

    integration = oauth_service.get_user_integration(db, session.user_id, "zoom")

    return {
        "connected": integration is not None,
        "account_email": integration.account_email if integration else None,
        "connected_at": integration.created_at.isoformat()
        if integration and integration.created_at
        else None,
        "token_expires_at": integration.token_expires_at.isoformat()
        if integration and integration.token_expires_at
        else None,
    }


class ZoomMeetingRead(BaseModel):
    """Zoom meeting response for list."""

    id: str
    topic: str
    start_time: str | None
    duration: int
    join_url: str
    surrogate_id: str | None
    intended_parent_id: str | None
    created_at: str


@router.get("/zoom/meetings")
def list_zoom_meetings(
    limit: int = 20,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> list[ZoomMeetingRead]:
    """List user's recently created Zoom meetings."""
    meetings = zoom_service.list_zoom_meetings(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        limit=limit,
    )

    return [
        ZoomMeetingRead(
            id=str(m.id),
            topic=m.topic,
            start_time=m.start_time.isoformat() if m.start_time else None,
            duration=m.duration,
            join_url=m.join_url,
            surrogate_id=str(m.surrogate_id) if m.surrogate_id else None,
            intended_parent_id=str(m.intended_parent_id) if m.intended_parent_id else None,
            created_at=m.created_at.isoformat(),
        )
        for m in meetings
    ]


class SendMeetingInviteRequest(BaseModel):
    """Request to send a Zoom meeting invite email."""

    recipient_email: str
    meeting_id: int
    join_url: str
    topic: str
    start_time: str | None = None
    duration: int = 30
    password: str | None = None
    contact_name: str
    surrogate_id: str | None = None


class SendMeetingInviteResponse(BaseModel):
    """Response from sending meeting invite."""

    email_log_id: str
    success: bool


@router.post(
    "/zoom/send-invite",
    response_model=SendMeetingInviteResponse,
    dependencies=[Depends(require_csrf_header)],
)
def send_zoom_meeting_invite(
    request: SendMeetingInviteRequest,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
) -> SendMeetingInviteResponse:
    """Send a Zoom meeting invite email using the org's template.

    Uses the 'Zoom Meeting Invite' template (auto-created if missing).
    """
    from app.services import zoom_service

    saved_meeting = zoom_service.get_invite_meeting_with_access(
        db, session, request.meeting_id, surrogate_id=request.surrogate_id
    )
    # Get host name for template
    user = user_service.get_user_by_id(db, session.user_id)
    host_name = user.display_name if user else "Your Host"

    org = org_service.get_org_by_id(db, session.org_id)
    org_timezone = org.timezone if org else "America/Los_Angeles"

    # Build meeting object for template
    meeting = (
        zoom_service._meeting_from_model(saved_meeting)
        if saved_meeting
        else zoom_service.ZoomMeeting(
            id=request.meeting_id,
            uuid="",  # Not needed for email
            topic=request.topic,
            start_time=request.start_time,
            duration=request.duration,
            timezone=org_timezone,
            join_url=request.join_url,
            start_url="",  # Not needed for attendee
            password=request.password,
        )
    )

    # Parse surrogate_id (best-effort; ignore if invalid or not authorized)
    surrogate_id = saved_meeting.surrogate_id if saved_meeting else None
    if saved_meeting is None and request.surrogate_id:
        try:
            parsed_surrogate_id = uuid.UUID(request.surrogate_id)
            from app.core.surrogate_access import check_surrogate_access
            from app.services import surrogate_service

            surrogate = surrogate_service.get_surrogate(db, session.org_id, parsed_surrogate_id)
            if surrogate:
                try:
                    check_surrogate_access(
                        surrogate,
                        session.role,
                        session.user_id,
                        db=db,
                        org_id=session.org_id,
                    )
                    surrogate_id = parsed_surrogate_id
                except HTTPException:
                    surrogate_id = None
        except ValueError:
            surrogate_id = None

    # Send invite
    email_log_id = zoom_service.send_meeting_invite(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        recipient_email=request.recipient_email,
        meeting=meeting,
        contact_name=request.contact_name,
        host_name=host_name,
        surrogate_id=surrogate_id,
    )

    if not email_log_id:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send invite email",
        )

    return SendMeetingInviteResponse(
        email_log_id=str(email_log_id),
        success=True,
    )
