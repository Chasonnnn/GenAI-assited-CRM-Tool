"""OAuth integration service.

Handles OAuth flows for Gmail, Zoom, and other third-party services.
Stores encrypted tokens per-user.
"""

import logging
import uuid
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet
from sqlalchemy.orm import Session

from app.core.async_utils import run_async
from app.core.config import settings
from app.core.safe_errors import exception_summary, safe_error_text
from app.db.enums import AlertSeverity, AlertType
from app.db.models import UserIntegration
from app.types import JsonObject

logger = logging.getLogger(__name__)


def _now_utc() -> datetime:
    """Timezone-aware UTC timestamp."""
    return datetime.now(UTC)


def _is_expired(expires_at: datetime) -> bool:
    """Return True if expires_at is in the past (treat naive datetimes as UTC)."""
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at <= _now_utc()


# ============================================================================
# Token Encryption
# ============================================================================


def _get_fernet() -> Fernet:
    """Get Fernet instance for encryption/decryption."""
    key = settings.FERNET_KEY.get_secret_value()
    if not key:
        raise ValueError("FERNET_KEY not configured")
    return Fernet(key.encode())


def encrypt_token(token: str) -> str:
    """Encrypt a token for storage."""
    fernet = _get_fernet()
    return fernet.encrypt(token.encode()).decode()


def decrypt_token(encrypted_token: str) -> str:
    """Decrypt a stored token."""
    fernet = _get_fernet()
    return fernet.decrypt(encrypted_token.encode()).decode()


# ============================================================================
# Integration CRUD
# ============================================================================


def get_user_integration(
    db: Session, user_id: uuid.UUID, integration_type: str
) -> UserIntegration | None:
    """Get a user's integration by type."""
    return (
        db.query(UserIntegration)
        .filter(
            UserIntegration.user_id == user_id,
            UserIntegration.integration_type == integration_type,
        )
        .first()
    )


def get_user_integrations(db: Session, user_id: uuid.UUID) -> list[UserIntegration]:
    """Get all integrations for a user."""
    return db.query(UserIntegration).filter(UserIntegration.user_id == user_id).all()


def save_integration(
    db: Session,
    user_id: uuid.UUID,
    integration_type: str,
    access_token: str,
    refresh_token: str | None = None,
    expires_in: int | None = None,
    account_email: str | None = None,
    granted_scopes: list[str] | None = None,
) -> UserIntegration:
    """Save or update a user's integration tokens."""
    integration = get_user_integration(db, user_id, integration_type)

    token_expires_at = None
    if expires_in:
        token_expires_at = _now_utc() + timedelta(seconds=expires_in)

    if integration:
        integration.access_token_encrypted = encrypt_token(access_token)
        if refresh_token:
            integration.refresh_token_encrypted = encrypt_token(refresh_token)
        integration.token_expires_at = token_expires_at
        if account_email:
            integration.account_email = account_email
        if granted_scopes is not None:
            integration.granted_scopes = granted_scopes
        integration.updated_at = _now_utc()
    else:
        integration = UserIntegration(
            user_id=user_id,
            integration_type=integration_type,
            access_token_encrypted=encrypt_token(access_token),
            refresh_token_encrypted=encrypt_token(refresh_token) if refresh_token else None,
            token_expires_at=token_expires_at,
            account_email=account_email,
            granted_scopes=granted_scopes,
        )
        db.add(integration)

    db.commit()
    db.refresh(integration)
    return integration


def delete_integration(db: Session, user_id: uuid.UUID, integration_type: str) -> bool:
    """Delete a user's integration."""
    integration = get_user_integration(db, user_id, integration_type)
    if integration:
        db.delete(integration)
        db.commit()
        return True
    return False


def get_access_token(db: Session, user_id: uuid.UUID, integration_type: str) -> str | None:
    """Get decrypted access token, refreshing if expired."""
    integration = get_user_integration(db, user_id, integration_type)
    if not integration:
        return None

    # Check if token is expired and needs refresh
    if integration.token_expires_at and _is_expired(integration.token_expires_at):
        if integration.refresh_token_encrypted:
            # Try to refresh
            refreshed = refresh_token(db, integration, integration_type)
            if not refreshed:
                return None

    return decrypt_token(integration.access_token_encrypted)


async def get_access_token_async(
    db: Session, user_id: uuid.UUID, integration_type: str
) -> str | None:
    """
    Async version of get_access_token for already-async endpoints.

    Avoids blocking the event loop when refreshing tokens.
    """
    integration = get_user_integration(db, user_id, integration_type)
    if not integration:
        return None

    # Check if token is expired and needs refresh
    if integration.token_expires_at and _is_expired(integration.token_expires_at):
        if integration.refresh_token_encrypted:
            refreshed = await refresh_token_async(db, integration, integration_type)
            if not refreshed:
                return None

    return decrypt_token(integration.access_token_encrypted)


# ============================================================================
# Gmail OAuth
# ============================================================================

GMAIL_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GMAIL_TOKEN_URL = "https://oauth2.googleapis.com/token"  # nosec B105
GMAIL_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/userinfo.email",
]

GOOGLE_CALENDAR_SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/tasks",
    "https://www.googleapis.com/auth/userinfo.email",
]

GCP_SCOPES = [
    "https://www.googleapis.com/auth/cloud-platform.read-only",
    "https://www.googleapis.com/auth/userinfo.email",
]


def _get_google_auth_url(scopes: list[str], redirect_uri: str, state: str) -> str:
    """Generate Google OAuth authorization URL for a scope set."""
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(scopes),
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": state,
    }
    return f"{GMAIL_AUTH_URL}?{urlencode(params)}"


def get_gmail_auth_url(redirect_uri: str, state: str) -> str:
    """Generate Gmail OAuth authorization URL."""
    return _get_google_auth_url(GMAIL_SCOPES, redirect_uri, state)


async def exchange_gmail_code(code: str, redirect_uri: str) -> JsonObject:
    """Exchange authorization code for tokens."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            GMAIL_TOKEN_URL,
            data={
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET.get_secret_value(),
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
            },
        )
        response.raise_for_status()
        return response.json()


async def get_gmail_user_info(access_token: str) -> JsonObject:
    """Get user info from Google."""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            GMAIL_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        return response.json()


async def refresh_gmail_token(refresh_token: str) -> JsonObject | None:
    """Refresh Gmail access token."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                GMAIL_TOKEN_URL,
                data={
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET.get_secret_value(),
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            response.raise_for_status()
            return response.json()
    except Exception as e:
        logger.error("Gmail token refresh failed: %s", exception_summary(e))
        return None


def get_google_calendar_auth_url(redirect_uri: str, state: str) -> str:
    """Generate Google Calendar OAuth authorization URL."""
    return _get_google_auth_url(GOOGLE_CALENDAR_SCOPES, redirect_uri, state)


async def exchange_google_calendar_code(code: str, redirect_uri: str) -> JsonObject:
    """Exchange authorization code for Google Calendar tokens."""
    return await exchange_gmail_code(code, redirect_uri)


async def get_google_calendar_user_info(access_token: str) -> JsonObject:
    """Get user info for Google Calendar integration."""
    return await get_gmail_user_info(access_token)


async def refresh_google_calendar_token(refresh_token: str) -> JsonObject | None:
    """Refresh Google Calendar access token."""
    return await refresh_gmail_token(refresh_token)


def get_gcp_auth_url(redirect_uri: str, state: str) -> str:
    """Generate Google Cloud OAuth authorization URL."""
    return _get_google_auth_url(GCP_SCOPES, redirect_uri, state)


async def exchange_gcp_code(code: str, redirect_uri: str) -> JsonObject:
    """Exchange authorization code for Google Cloud tokens."""
    return await exchange_gmail_code(code, redirect_uri)


async def get_gcp_user_info(access_token: str) -> JsonObject:
    """Get user info for Google Cloud integration."""
    return await get_gmail_user_info(access_token)


async def refresh_gcp_token(refresh_token: str) -> JsonObject | None:
    """Refresh Google Cloud access token."""
    return await refresh_gmail_token(refresh_token)


# ============================================================================
# Zoom OAuth
# ============================================================================

ZOOM_AUTH_URL = "https://zoom.us/oauth/authorize"
ZOOM_TOKEN_URL = "https://zoom.us/oauth/token"  # nosec B105
ZOOM_USER_URL = "https://api.zoom.us/v2/users/me"


def get_zoom_auth_url(redirect_uri: str, state: str) -> str:
    """Generate Zoom OAuth authorization URL."""
    params = {
        "client_id": settings.ZOOM_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "state": state,
    }
    return f"{ZOOM_AUTH_URL}?{urlencode(params)}"


async def exchange_zoom_code(code: str, redirect_uri: str) -> JsonObject:
    """Exchange Zoom authorization code for tokens."""
    import base64

    credentials = base64.b64encode(
        f"{settings.ZOOM_CLIENT_ID}:{settings.ZOOM_CLIENT_SECRET.get_secret_value()}".encode()
    ).decode()

    async with httpx.AsyncClient() as client:
        response = await client.post(
            ZOOM_TOKEN_URL,
            headers={
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
            },
        )
        response.raise_for_status()
        return response.json()


async def get_zoom_user_info(access_token: str) -> JsonObject:
    """Get user info from Zoom."""
    async with httpx.AsyncClient() as client:
        response = await client.get(
            ZOOM_USER_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        return response.json()


async def refresh_zoom_token(refresh_token: str) -> JsonObject | None:
    """Refresh Zoom access token."""
    import base64

    try:
        credentials = base64.b64encode(
            f"{settings.ZOOM_CLIENT_ID}:{settings.ZOOM_CLIENT_SECRET.get_secret_value()}".encode()
        ).decode()

        async with httpx.AsyncClient() as client:
            response = await client.post(
                ZOOM_TOKEN_URL,
                headers={
                    "Authorization": f"Basic {credentials}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data={
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            response.raise_for_status()
            return response.json()
    except Exception as e:
        logger.error("Zoom token refresh failed: %s", exception_summary(e))
        return None


# =============================================================================
# Audit Helpers
# =============================================================================


def _log_token_refresh(db: Session, integration: UserIntegration, integration_type: str) -> None:
    """Best-effort audit log for token refresh events."""
    try:
        from app.db.enums import AuditEventType
        from app.services import audit_service, membership_service

        membership = membership_service.get_membership_by_user_id(db, integration.user_id)
        if not membership:
            return

        audit_service.log_event(
            db=db,
            org_id=membership.organization_id,
            event_type=AuditEventType.INTEGRATION_TOKEN_REFRESHED,
            actor_user_id=integration.user_id,
            target_type="user_integration",
            target_id=integration.id,
            details={"integration_type": integration_type},
        )
    except Exception as exc:
        logger.warning(f"Token refresh audit log failed: {exc}")


# ============================================================================
# Generic Refresh
# ============================================================================


def refresh_token(db: Session, integration: UserIntegration, integration_type: str) -> bool:
    """Refresh an expired token. Returns True if successful.

    Note: This function bridges to async refresh without creating a request-thread event loop.
    """
    if not integration.refresh_token_encrypted:
        return False

    refresh = decrypt_token(integration.refresh_token_encrypted)

    async def do_refresh():
        if integration_type == "gmail":
            return await refresh_gmail_token(refresh)
        if integration_type == "google_calendar":
            return await refresh_google_calendar_token(refresh)
        if integration_type == "gcp":
            return await refresh_gcp_token(refresh)
        elif integration_type == "zoom":
            return await refresh_zoom_token(refresh)
        return None

    try:
        result = run_async(do_refresh())

        if not result:
            return False

        # Update tokens
        integration.access_token_encrypted = encrypt_token(result["access_token"])
        if "refresh_token" in result:
            integration.refresh_token_encrypted = encrypt_token(result["refresh_token"])
        if "expires_in" in result:
            integration.token_expires_at = _now_utc() + timedelta(seconds=result["expires_in"])
        integration.updated_at = _now_utc()
        _log_token_refresh(db, integration, integration_type)
        db.commit()
        return True
    except Exception as e:
        logger.error("Token refresh failed for %s: %s", integration_type, exception_summary(e))
        # Create system alert for token refresh failure
        _create_token_refresh_alert(db, integration.user_id, integration_type, safe_error_text(e))
        return False


async def refresh_token_async(
    db: Session, integration: UserIntegration, integration_type: str
) -> bool:
    """Async-safe token refresh for use in async endpoints."""
    if not integration.refresh_token_encrypted:
        return False

    refresh = decrypt_token(integration.refresh_token_encrypted)

    try:
        if integration_type == "gmail":
            result = await refresh_gmail_token(refresh)
        elif integration_type == "google_calendar":
            result = await refresh_google_calendar_token(refresh)
        elif integration_type == "gcp":
            result = await refresh_gcp_token(refresh)
        elif integration_type == "zoom":
            result = await refresh_zoom_token(refresh)
        else:
            return False

        if not result:
            return False

        integration.access_token_encrypted = encrypt_token(result["access_token"])
        if "refresh_token" in result:
            integration.refresh_token_encrypted = encrypt_token(result["refresh_token"])
        if "expires_in" in result:
            integration.token_expires_at = _now_utc() + timedelta(seconds=result["expires_in"])
        integration.updated_at = _now_utc()
        _log_token_refresh(db, integration, integration_type)
        db.commit()
        return True
    except Exception as e:
        logger.error(
            "Async token refresh failed for %s: %s", integration_type, exception_summary(e)
        )
        # Create system alert for token refresh failure
        _create_token_refresh_alert(db, integration.user_id, integration_type, safe_error_text(e))
        return False


def _create_token_refresh_alert(
    db: Session, user_id: uuid.UUID, integration_type: str, error_msg: str
) -> None:
    """Create system alert for token refresh failure."""
    try:
        from app.db.models import Membership
        from app.services import alert_service

        # Get user's org_id
        membership = (
            db.query(Membership)
            .filter(Membership.user_id == user_id, Membership.is_active.is_(True))
            .first()
        )
        if not membership:
            return

        alert_service.record_alert_isolated(
            org_id=membership.organization_id,
            alert_type=AlertType.OAUTH_TOKEN_REFRESH_FAILED,
            severity=AlertSeverity.CRITICAL,
            title=f"{integration_type.title()} token refresh failed",
            message=error_msg[:500],
            integration_key=integration_type,
            error_class="TokenRefreshError",
        )
    except Exception:
        logger.exception(
            "Failed to prepare token refresh alert",
            extra={
                "user_id": str(user_id),
                "integration_type": integration_type,
            },
        )
