"""
WebSocket router for real-time notifications.

Provides a WebSocket endpoint that:
1. Authenticates users via JWT cookie
2. Maintains persistent connections
3. Sends real-time notifications when events occur
"""

import asyncio
import time
from urllib.parse import urlparse
from uuid import UUID

from anyio import CapacityLimiter, to_thread
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, WebSocketException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import COOKIE_NAME
from app.core.security import decode_session_token
from app.core.structured_logging import log_structured_event
from app.core.websocket import (
    MAX_AGE_CLOSE_CODE,
    MAX_AGE_CLOSE_REASON,
    connection_close_after_seconds,
    manager,
    send_ws_to_org,
    send_ws_to_user,
)
from app.db.session import SessionLocal
from app.services import session_service

# Normal closure and going away; other codes (1005, 1006, ...) mean the client dropped.
# The server's own max-age close (MAX_AGE_CLOSE_CODE) never reaches this check: the server
# ends the loop itself, so no client disconnect is received.
_CLEAN_CLOSE_CODES = frozenset({1000, 1001})

router = APIRouter(prefix="/ws", tags=["WebSocket"])
# Periodic DB check to close revoked sessions if Redis pub/sub is unavailable.
SESSION_RECHECK_SECONDS = 60
# Keep WebSocket database waits from consuming HTTP worker capacity.
_websocket_db_limiter = CapacityLimiter(2)


def _normalize_origin(origin: str) -> str:
    return origin.rstrip("/")


def _origin_host(origin: str | None) -> str | None:
    if not origin:
        return None
    parsed = urlparse(_normalize_origin(origin))
    return (parsed.hostname or "").lower() or None


def _websocket_error_code(reason: str) -> str:
    return "websocket_" + reason.lower().replace(" ", "_")


async def _reject_websocket(
    websocket: WebSocket,
    *,
    code: int,
    reason: str,
    origin: str | None,
    user_id: UUID | None = None,
    org_id: UUID | None = None,
) -> None:
    log_structured_event(
        "websocket_connection_rejected",
        route="/ws/notifications",
        path="/ws/notifications",
        status=403,
        error_code=_websocket_error_code(reason),
        websocket_close_code=code,
        websocket_close_reason=reason,
        origin_host=_origin_host(origin),
        user_id=str(user_id) if user_id else None,
        org_id=str(org_id) if org_id else None,
    )
    await websocket.close(code=code, reason=reason)


def _allowed_origins() -> set[str]:
    """Get static list of allowed origins (for backwards compatibility)."""
    return {_normalize_origin(origin) for origin in settings.cors_allowed_origins if origin}


def validate_websocket_origin(origin: str | None, db: Session) -> bool:
    """
    Validate a WebSocket origin against known org domains or static origins.

    This is used by tests and can be reused by callers that already have a DB session.
    """
    if not origin:
        return False

    normalized = _normalize_origin(origin)
    if normalized in _allowed_origins():
        return True

    from urllib.parse import urlparse

    from app.services import org_service

    parsed = urlparse(normalized)
    host = (parsed.hostname or "").lower()
    if not host:
        return False

    if settings.is_dev and (
        host in ("localhost", "127.0.0.1") or host.endswith(".localhost") or host.endswith(".test")
    ):
        return True

    return org_service.get_org_by_host(db, host) is not None


def _validate_websocket_origin(origin: str | None, *, is_dev: bool) -> bool:
    """
    Validate WebSocket origin dynamically.

    Allows:
    - Any origin in dev mode
    - Static CORS_ORIGINS list
    - Dynamic {slug}.{PLATFORM_BASE_DOMAIN} subdomains
    """
    if is_dev:
        return True
    if not origin:
        return False

    normalized = _normalize_origin(origin)

    # Check static list first
    if normalized in _allowed_origins():
        return True

    # Extract hostname from origin (https://ewi.surrogacyforce.com -> ewi.surrogacyforce.com)
    from urllib.parse import urlparse

    parsed = urlparse(normalized)
    host = (parsed.hostname or "").lower()

    if not host:
        return False

    # Allow any *.{PLATFORM_BASE_DOMAIN} subdomain (will be validated at session level)
    base_domain = settings.PLATFORM_BASE_DOMAIN
    if base_domain and host.endswith(f".{base_domain}"):
        slug = host.removesuffix(f".{base_domain}")
        # Basic slug format check (actual org validation happens during auth)
        if slug and slug.replace("-", "").isalnum():
            return True

    return False


def _origin_is_allowed(origin: str | None, *, allowed: set[str], is_dev: bool) -> bool:
    """Legacy function for backwards compatibility."""
    return _validate_websocket_origin(origin, is_dev=is_dev)


def _authorize_websocket_session(
    token_hash: str, user_id: UUID, org_id: UUID | None, origin: str | None
) -> UUID:
    """Own the database session entirely inside the worker thread."""
    from app.services import membership_service, org_service

    with SessionLocal() as db:
        db_session = session_service.get_session_by_token_hash(db, token_hash)
        if not db_session:
            raise WebSocketException(code=4001, reason="Session revoked")
        if not org_id:
            org_id = db_session.organization_id
        if not membership_service.get_membership_for_org(db, org_id, user_id):
            raise WebSocketException(code=4001, reason="Membership inactive")

        if origin and not settings.is_dev:
            org = org_service.get_org_by_id(db, org_id, include_deleted=True)
            if org:
                origin_host = (urlparse(origin).hostname or "").lower()
                expected_host = f"{org.slug}.{settings.PLATFORM_BASE_DOMAIN}"
                if (
                    origin_host != expected_host
                    and _normalize_origin(origin) not in _allowed_origins()
                ):
                    raise WebSocketException(code=4003, reason="Origin invalid for organization")
        return org_id


def _websocket_session_is_active(token_hash: str) -> bool:
    with SessionLocal() as db:
        return session_service.get_session_by_token_hash(db, token_hash) is not None


@router.websocket("/notifications")
async def websocket_notifications(
    websocket: WebSocket,
):
    """
    WebSocket endpoint for real-time notifications.

    Authenticates via session cookie (browser clients only).
    Requires an allowed Origin header.

    Once connected, the server pushes:
    - notifications (type: 'notification')
    - unread counts (type: 'count_update')
    - dashboard stats (type: 'stats_update')
    """
    origin = websocket.headers.get("origin")
    user_id = None
    org_id = None
    token_hash = None

    if not origin and not settings.is_dev:
        await _reject_websocket(
            websocket,
            code=4003,
            reason="Origin required",
            origin=origin,
        )
        return
    allowed = _allowed_origins()
    if origin and not _origin_is_allowed(origin, allowed=allowed, is_dev=settings.is_dev):
        await _reject_websocket(
            websocket,
            code=4003,
            reason="Origin not allowed",
            origin=origin,
        )
        return

    # Authenticate
    def _mfa_verified(payload: dict) -> bool:
        if payload.get("mfa_required", True) and not payload.get("mfa_verified", False):
            return False
        return True

    cookie = websocket.cookies.get(COOKIE_NAME)
    if not cookie:
        await _reject_websocket(
            websocket,
            code=4001,
            reason="Authentication required",
            origin=origin,
        )
        return

    try:
        payload = decode_session_token(cookie)
    except Exception:
        await _reject_websocket(
            websocket,
            code=4001,
            reason="Invalid token",
            origin=origin,
        )
        return

    if not _mfa_verified(payload):
        await _reject_websocket(
            websocket,
            code=4003,
            reason="MFA required",
            origin=origin,
        )
        return

    user_id = UUID(payload["sub"])
    if "org_id" in payload:
        org_id = UUID(payload["org_id"])
    token_hash = session_service.hash_token(cookie)

    # Enforce session revocation for WebSocket connections
    if not token_hash:
        await _reject_websocket(
            websocket,
            code=4001,
            reason="Authentication required",
            origin=origin,
            user_id=user_id,
            org_id=org_id,
        )
        return
    try:
        org_id = await to_thread.run_sync(
            _authorize_websocket_session,
            token_hash,
            user_id,
            org_id,
            origin,
            limiter=_websocket_db_limiter,
        )
    except WebSocketException as exc:
        await _reject_websocket(
            websocket,
            code=exc.code,
            reason=exc.reason,
            origin=origin,
            user_id=user_id,
            org_id=org_id,
        )
        return

    # Register connection with org tracking
    await manager.connect(websocket, user_id, org_id, token_hash=token_hash)

    connected_at = last_recheck = time.monotonic()
    close_after = connection_close_after_seconds()
    try:
        # Keep connection alive, handle incoming messages (heartbeat/pings)
        while True:
            now = time.monotonic()
            age_left = close_after - (now - connected_at)
            if age_left <= 0:
                # Close before the platform request timeout cuts the socket (seen as 1005).
                await websocket.close(code=MAX_AGE_CLOSE_CODE, reason=MAX_AGE_CLOSE_REASON)
                break
            timeout = min(
                max(1.0, SESSION_RECHECK_SECONDS - (now - last_recheck)),
                age_left,
            )
            try:
                # Wait for client messages (pings, close, etc.)
                data = await asyncio.wait_for(websocket.receive_text(), timeout=timeout)

                # Handle ping
                if data == "ping":
                    await websocket.send_text("pong")
            except TimeoutError:
                pass
            except WebSocketDisconnect as exc:
                # Feeds the websocket_client_disconnects log metric (infra/terraform/monitoring.tf).
                # uvicorn's websockets-sansio protocol logs nothing when a client drops.
                if exc.code not in _CLEAN_CLOSE_CODES:
                    log_structured_event(
                        "websocket_client_disconnect",
                        route="/ws/notifications",
                        websocket_close_code=exc.code,
                    )
                break

            if time.monotonic() - last_recheck >= SESSION_RECHECK_SECONDS:
                if not await to_thread.run_sync(
                    _websocket_session_is_active, token_hash, limiter=_websocket_db_limiter
                ):
                    await websocket.close(code=4001, reason="Session revoked")
                    break
                last_recheck = time.monotonic()
    finally:
        await manager.disconnect(websocket, user_id)


# Helper function to push notifications (used by notification_service)
async def push_notification(user_id: UUID, notification: dict):
    """Push a notification to a connected user."""
    await send_ws_to_user(
        user_id,
        {
            "type": "notification",
            "data": notification,
        },
    )


async def push_dashboard_stats(org_id: UUID, stats: dict):
    """Push updated dashboard stats to all connected users in an organization."""
    await send_ws_to_org(
        org_id,
        {
            "type": "stats_update",
            "data": stats,
        },
    )
