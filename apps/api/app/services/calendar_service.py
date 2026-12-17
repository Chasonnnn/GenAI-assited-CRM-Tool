"""Calendar service - Google Calendar integration for appointments.

Handles:
- Freebusy queries to check availability
- Event creation/update/deletion
- OAuth token management

Note: Requires calendar.readonly and calendar.events scopes.
"""

import logging
import secrets
from datetime import UTC, datetime, timedelta
from typing import NotRequired, TypedDict
from urllib.parse import quote, unquote
from uuid import UUID, uuid4

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.safe_errors import exception_summary
from app.core.security import verify_secret
from app.services import oauth_service
from app.services.http_service import DEFAULT_RETRY_STATUSES, request_with_retries

logger = logging.getLogger(__name__)
GOOGLE_CALENDAR_TIMEOUT_SECONDS = 30.0
GOOGLE_CALENDAR_RETRY_ATTEMPTS = 3
GOOGLE_CALENDAR_RETRY_BASE_DELAY = 0.5
GOOGLE_CALENDAR_RETRY_MAX_DELAY = 4.0

# =============================================================================
# Types
# =============================================================================


class CalendarEvent(TypedDict):
    """A calendar event."""

    id: str
    summary: str
    start: datetime
    end: datetime
    html_link: str
    is_all_day: bool


class CalendarEventsResult(TypedDict):
    """Calendar fetch result with connection state."""

    connected: bool
    events: list[CalendarEvent]
    error: str | None
    complete: NotRequired[bool]


class _CalendarEventSnapshot(TypedDict):
    """Events collected from one calendar and whether the snapshot is complete."""

    events: list[CalendarEvent]
    complete: bool


class CalendarWatchResult(TypedDict):
    """Result from Google events.watch."""

    channel_id: str
    resource_id: str
    expires_at: datetime | None


class CalendarDiscoveryError(RuntimeError):
    """Raised when the connected account's calendar list cannot be discovered."""


class GoogleEventConflict(RuntimeError):
    """The exact Google resource changed before a conditional write."""


class LinkedGoogleEvent(TypedDict):
    id: str
    etag: str
    start: datetime | None
    end: datetime | None
    status: str
    organizer_email: str | None
    organizer_self: bool
    attendee_emails: list[str]


WATCH_RENEW_BUFFER = timedelta(hours=6)
WATCH_CHANNEL_TTL_SECONDS = 24 * 60 * 60


# =============================================================================
# Token Management
# =============================================================================


async def get_google_access_token(
    db: Session,
    user_id: UUID,
) -> str | None:
    """
    Get a valid Google Calendar access token for a user.

    Refreshes the token if expired.
    Returns None if no integration exists.
    """
    return await oauth_service.get_access_token_async(db, user_id, "google_calendar")


# =============================================================================
# Google Push Channels (events.watch)
# =============================================================================


def _calendar_events_endpoint(calendar_id: str) -> str:
    encoded = quote(unquote(calendar_id), safe="")
    return f"https://www.googleapis.com/calendar/v3/calendars/{encoded}/events"


def _calendar_event_endpoint(calendar_id: str, event_id: str) -> str:
    encoded_event_id = quote(unquote(event_id), safe="")
    return f"{_calendar_events_endpoint(calendar_id)}/{encoded_event_id}"


def _channel_stop_endpoint() -> str:
    return "https://www.googleapis.com/calendar/v3/channels/stop"


def _google_calendar_webhook_address() -> str:
    base = (settings.API_BASE_URL or "").strip()
    if not base:
        raise ValueError("API_BASE_URL must be configured for Google Calendar push channels")
    return f"{base.rstrip('/')}/webhooks/google-calendar"


def _parse_google_watch_expiration(value: object | None) -> datetime | None:
    if value is None:
        return None
    try:
        # Google returns epoch milliseconds as string.
        expiration_ms = int(str(value))
    except TypeError, ValueError:
        return None
    if expiration_ms <= 0:
        return None
    return datetime.fromtimestamp(expiration_ms / 1000, tz=UTC)


def _watch_is_fresh(expires_at: datetime | None, *, renew_before: timedelta) -> bool:
    if not expires_at:
        return False
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at > (datetime.now(UTC) + renew_before)


def verify_watch_channel_token(
    encrypted_token: str | None,
    provided_token: str | None,
) -> bool:
    if not encrypted_token:
        return False
    try:
        expected = oauth_service.decrypt_token(encrypted_token)
    except Exception:
        return False
    return verify_secret(provided_token, expected)


async def _post_google_events_watch(
    *,
    access_token: str,
    calendar_id: str,
    channel_id: str,
    channel_token: str,
    ttl_seconds: int,
) -> CalendarWatchResult | None:
    payload = {
        "id": channel_id,
        "type": "web_hook",
        "address": _google_calendar_webhook_address(),
        "token": channel_token,
    }
    if ttl_seconds > 0:
        payload["params"] = {"ttl": str(ttl_seconds)}

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{_calendar_events_endpoint(calendar_id)}/watch",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=30.0,
        )
        if response.status_code not in (200, 201):
            logger.warning(
                "Failed to start Google Calendar watch: status=%s",
                response.status_code,
            )
            return None

        data = response.json()
        resource_id = data.get("resourceId")
        if not resource_id:
            logger.warning("Google Calendar watch response missing resourceId")
            return None

        return CalendarWatchResult(
            channel_id=channel_id,
            resource_id=resource_id,
            expires_at=_parse_google_watch_expiration(data.get("expiration")),
        )


async def _post_google_channel_stop(
    *,
    access_token: str,
    channel_id: str,
    resource_id: str,
) -> bool:
    async with httpx.AsyncClient() as client:
        response = await client.post(
            _channel_stop_endpoint(),
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            json={"id": channel_id, "resourceId": resource_id},
            timeout=15.0,
        )
    return response.status_code in (200, 204)


async def stop_google_calendar_watch(
    db: Session,
    user_id: UUID,
    *,
    calendar_id: str = "primary",
) -> bool:
    """
    Stop an existing Google Calendar push channel and clear local metadata.

    Returns True when local metadata was cleared, even if remote stop was not needed.
    """
    del calendar_id  # Reserved for future multi-calendar watch support.

    integration = oauth_service.get_user_integration(db, user_id, "google_calendar")
    if not integration:
        return False

    channel_id = integration.google_calendar_channel_id
    resource_id = integration.google_calendar_resource_id
    if not channel_id and not resource_id:
        return False

    access_token = await get_google_access_token(db, user_id)
    if access_token and channel_id and resource_id:
        try:
            stopped = await _post_google_channel_stop(
                access_token=access_token,
                channel_id=channel_id,
                resource_id=resource_id,
            )
            if not stopped:
                logger.warning("Google Calendar channel stop failed for user=%s", user_id)
        except Exception as exc:
            logger.error(
                "Google Calendar channel stop raised for user=%s: %s",
                user_id,
                exception_summary(exc),
            )

    integration.google_calendar_channel_id = None
    integration.google_calendar_resource_id = None
    integration.google_calendar_channel_token_encrypted = None
    integration.google_calendar_watch_expires_at = None
    integration.updated_at = datetime.now(UTC)
    db.commit()
    return True


async def ensure_google_calendar_watch(
    *,
    db: Session,
    user_id: UUID,
    calendar_id: str = "primary",
    renew_before: timedelta = WATCH_RENEW_BUFFER,
    channel_ttl_seconds: int = WATCH_CHANNEL_TTL_SECONDS,
) -> bool:
    """
    Ensure an active Google Calendar events.watch subscription for the user.

    Returns True if a new/renewed channel was created, False if unchanged or unable.
    """
    integration = oauth_service.get_user_integration(db, user_id, "google_calendar")
    if not integration:
        return False

    has_watch_metadata = bool(
        integration.google_calendar_channel_id
        and integration.google_calendar_resource_id
        and integration.google_calendar_channel_token_encrypted
    )
    if has_watch_metadata and _watch_is_fresh(
        integration.google_calendar_watch_expires_at,
        renew_before=renew_before,
    ):
        return False

    access_token = await get_google_access_token(db, user_id)
    if not access_token:
        logger.warning("Cannot ensure Google Calendar watch: no access token for user=%s", user_id)
        return False

    old_channel_id = integration.google_calendar_channel_id
    old_resource_id = integration.google_calendar_resource_id
    if old_channel_id and old_resource_id:
        try:
            await _post_google_channel_stop(
                access_token=access_token,
                channel_id=old_channel_id,
                resource_id=old_resource_id,
            )
        except Exception:
            logger.warning(
                "Best-effort old Google Calendar channel stop failed for user=%s",
                user_id,
            )

    new_channel_id = str(uuid4())
    channel_token = secrets.token_urlsafe(32)

    watch_result = await _post_google_events_watch(
        access_token=access_token,
        calendar_id=calendar_id,
        channel_id=new_channel_id,
        channel_token=channel_token,
        ttl_seconds=channel_ttl_seconds,
    )
    if not watch_result:
        return False

    integration.google_calendar_channel_id = watch_result["channel_id"]
    integration.google_calendar_resource_id = watch_result["resource_id"]
    integration.google_calendar_channel_token_encrypted = oauth_service.encrypt_token(channel_token)
    integration.google_calendar_watch_expires_at = watch_result["expires_at"]
    integration.updated_at = datetime.now(UTC)
    db.commit()
    return True


# =============================================================================
# Event Fetching (Read)
# =============================================================================


async def _fetch_google_events_snapshot(
    access_token: str,
    calendar_id: str,
    time_min: datetime,
    time_max: datetime,
    max_results_per_page: int = 250,
    max_total_results: int = 500,
) -> _CalendarEventSnapshot:
    """
    Fetch one Google Calendar event snapshot with completeness metadata.

    Features:
    - singleEvents=true: Expands recurring events into individual instances
    - Handles pagination via nextPageToken
    - Detects all-day events (date vs dateTime)
    - Caps total results to prevent runaway loops

    A snapshot is incomplete if a request fails, Google returns a non-success
    response, or the local result cap is reached while another page remains.
    """
    events: list[CalendarEvent] = []
    page_token: str | None = None
    complete = False

    try:
        async with httpx.AsyncClient(timeout=GOOGLE_CALENDAR_TIMEOUT_SECONDS) as client:
            while len(events) < max_total_results:
                params = {
                    "timeMin": time_min.isoformat(),
                    "timeMax": time_max.isoformat(),
                    "singleEvents": "true",  # Expand recurring events
                    "showDeleted": "false",
                    "orderBy": "startTime",
                    "maxResults": str(min(max_results_per_page, max_total_results - len(events))),
                }
                if page_token:
                    params["pageToken"] = page_token

                async def request_fn() -> httpx.Response:
                    return await client.get(
                        _calendar_events_endpoint(calendar_id),
                        headers={"Authorization": f"Bearer {access_token}"},
                        params=params,
                    )

                response = await request_with_retries(
                    request_fn,
                    max_attempts=GOOGLE_CALENDAR_RETRY_ATTEMPTS,
                    base_delay=GOOGLE_CALENDAR_RETRY_BASE_DELAY,
                    max_delay=GOOGLE_CALENDAR_RETRY_MAX_DELAY,
                    retry_statuses=DEFAULT_RETRY_STATUSES,
                )

                if response.status_code != 200:
                    break

                data = response.json()
                items = data.get("items", [])

                for item in items:
                    if len(events) >= max_total_results:
                        break

                    # Parse start/end - handle all-day vs timed events
                    start_data = item.get("start", {})
                    end_data = item.get("end", {})

                    is_all_day = "date" in start_data and "dateTime" not in start_data

                    if is_all_day:
                        # All-day event: date only, convert to datetime at midnight UTC
                        start_str = start_data.get("date", "")
                        end_str = end_data.get("date", "")
                        try:
                            start_dt = datetime.fromisoformat(start_str).replace(tzinfo=UTC)
                            end_dt = datetime.fromisoformat(end_str).replace(tzinfo=UTC)
                        except ValueError:
                            continue
                    else:
                        # Timed event
                        start_str = start_data.get("dateTime", "")
                        end_str = end_data.get("dateTime", "")
                        try:
                            start_dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
                            end_dt = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
                        except ValueError:
                            continue

                    events.append(
                        CalendarEvent(
                            id=item.get("id", ""),
                            summary=(item.get("summary") or "").strip() or "(No title)",
                            start=start_dt,
                            end=end_dt,
                            html_link=item.get("htmlLink", ""),
                            is_all_day=is_all_day,
                        )
                    )

                # Check for more pages
                page_token = data.get("nextPageToken")
                if not page_token:
                    complete = True
                    break

    except Exception as exc:
        logger.warning("Google Calendar events fetch failed error_type=%s", type(exc).__name__)

    return {"events": events, "complete": complete}


async def get_google_events(
    access_token: str,
    calendar_id: str,
    time_min: datetime,
    time_max: datetime,
    max_results_per_page: int = 250,
    max_total_results: int = 500,
) -> list[CalendarEvent]:
    """Fetch Google Calendar events while preserving the legacy list API."""
    snapshot = await _fetch_google_events_snapshot(
        access_token=access_token,
        calendar_id=calendar_id,
        time_min=time_min,
        time_max=time_max,
        max_results_per_page=max_results_per_page,
        max_total_results=max_total_results,
    )
    return snapshot["events"]


async def list_google_calendar_ids(
    access_token: str,
    *,
    max_results_per_page: int = 250,
    max_total_results: int = 500,
) -> list[str]:
    """
    Fetch visible calendar IDs for the connected Google account.

    Retries transient failures and raises if discovery remains unavailable.

    Callers performing read-only operations may fall back to `primary`. Callers
    that reconcile deletions must treat discovery failure as an incomplete
    snapshot and stop before applying destructive changes.
    """
    calendar_ids: list[str] = ["primary"]
    page_token: str | None = None

    try:
        async with httpx.AsyncClient(timeout=GOOGLE_CALENDAR_TIMEOUT_SECONDS) as client:
            while len(calendar_ids) < max_total_results:
                params = {
                    "showDeleted": "false",
                    "showHidden": "false",
                    "minAccessRole": "reader",
                    "maxResults": str(
                        min(max_results_per_page, max_total_results - len(calendar_ids))
                    ),
                }
                if page_token:
                    params["pageToken"] = page_token

                async def request_fn() -> httpx.Response:
                    return await client.get(
                        "https://www.googleapis.com/calendar/v3/users/me/calendarList",
                        headers={"Authorization": f"Bearer {access_token}"},
                        params=params,
                    )

                response = await request_with_retries(
                    request_fn,
                    max_attempts=GOOGLE_CALENDAR_RETRY_ATTEMPTS,
                    base_delay=GOOGLE_CALENDAR_RETRY_BASE_DELAY,
                    max_delay=GOOGLE_CALENDAR_RETRY_MAX_DELAY,
                    retry_statuses=DEFAULT_RETRY_STATUSES,
                )
                if response.status_code != 200:
                    logger.warning(
                        "Google Calendar discovery failed status=%s", response.status_code
                    )
                    raise CalendarDiscoveryError("calendar discovery unavailable")

                data = response.json()
                items = data.get("items", [])
                for item in items:
                    calendar_id = (item.get("id") or "").strip()
                    if calendar_id:
                        calendar_ids.append(calendar_id)
                    if len(calendar_ids) >= max_total_results:
                        break

                page_token = data.get("nextPageToken")
                if not page_token:
                    break
    except httpx.RequestError as exc:
        logger.warning(
            "Google Calendar discovery request failed error_type=%s",
            type(exc).__name__,
        )
        raise
    except CalendarDiscoveryError:
        raise
    except (AttributeError, TypeError, ValueError) as exc:
        logger.warning(
            "Google Calendar discovery response was invalid error_type=%s",
            type(exc).__name__,
        )
        raise CalendarDiscoveryError("calendar discovery response invalid") from exc

    deduped: list[str] = []
    seen: set[str] = set()
    for calendar_id in calendar_ids:
        if calendar_id in seen:
            continue
        seen.add(calendar_id)
        deduped.append(calendar_id)

    return deduped or ["primary"]


async def list_writable_google_calendar_ids(access_token: str) -> list[str]:
    """Discover concrete writable calendars; never substitute the primary alias."""
    ids: list[str] = []
    page_token: str | None = None
    async with httpx.AsyncClient(timeout=GOOGLE_CALENDAR_TIMEOUT_SECONDS) as client:
        while True:
            params = {"minAccessRole": "writer", "maxResults": "250"}
            if page_token:
                params["pageToken"] = page_token
            response = await client.get(
                "https://www.googleapis.com/calendar/v3/users/me/calendarList",
                headers={"Authorization": f"Bearer {access_token}"},
                params=params,
            )
            if response.status_code != 200:
                raise CalendarDiscoveryError("writable Google calendars unavailable")
            data = response.json()
            for item in data.get("items", []):
                calendar_id = item.get("id")
                if item.get("accessRole") in {"owner", "writer"} and isinstance(calendar_id, str):
                    ids.append(calendar_id)
            page_token = data.get("nextPageToken")
            if not page_token:
                break
            if len(ids) >= 500:
                raise CalendarDiscoveryError("writable Google calendar list incomplete")
    return list(dict.fromkeys(ids))


async def get_linked_google_event(
    access_token: str, calendar_id: str, event_id: str
) -> LinkedGoogleEvent | None:
    """Read one exact event with the version and ownership needed for safe writes."""
    async with httpx.AsyncClient(timeout=GOOGLE_CALENDAR_TIMEOUT_SECONDS) as client:
        response = await client.get(
            _calendar_event_endpoint(calendar_id, event_id),
            headers={"Authorization": f"Bearer {access_token}"},
        )
    if response.status_code in {404, 410}:
        return None
    if response.status_code != 200:
        raise RuntimeError("Google event lookup failed")
    return _linked_google_event_from_response(response)


def _linked_google_event_from_response(response: httpx.Response) -> LinkedGoogleEvent:
    data = response.json()
    status = data.get("status", "confirmed")
    start_text = (data.get("start") or {}).get("dateTime")
    end_text = (data.get("end") or {}).get("dateTime")
    etag = data.get("etag") or response.headers.get("ETag")
    if not isinstance(etag, str) or not etag:
        raise RuntimeError("Google event version is unavailable")
    if status != "cancelled" and not all(
        isinstance(value, str) and value for value in (start_text, end_text)
    ):
        raise RuntimeError("Google event is not timed")
    organizer = data.get("organizer") or {}
    return LinkedGoogleEvent(
        id=str(data.get("id") or ""),
        etag=etag,
        start=datetime.fromisoformat(start_text.replace("Z", "+00:00")).astimezone(UTC)
        if start_text
        else None,
        end=datetime.fromisoformat(end_text.replace("Z", "+00:00")).astimezone(UTC)
        if end_text
        else None,
        status=status,
        organizer_email=organizer.get("email"),
        organizer_self=organizer.get("self") is True,
        attendee_emails=[
            email
            for attendee in data.get("attendees", [])
            if isinstance(attendee, dict) and isinstance((email := attendee.get("email")), str)
        ],
    )


async def update_linked_google_event(
    access_token: str,
    calendar_id: str,
    event_id: str,
    *,
    etag: str,
    start: datetime,
    end: datetime,
) -> LinkedGoogleEvent:
    """Patch only the time interval and require the observed provider version."""
    async with httpx.AsyncClient(timeout=GOOGLE_CALENDAR_TIMEOUT_SECONDS) as client:
        response = await client.patch(
            _calendar_event_endpoint(calendar_id, event_id),
            headers={"Authorization": f"Bearer {access_token}", "If-Match": etag},
            params={"sendUpdates": "all"},
            json={
                "start": {"dateTime": start.isoformat()},
                "end": {"dateTime": end.isoformat()},
            },
        )
    if response.status_code == 412:
        raise GoogleEventConflict("Google event changed")
    if response.status_code != 200:
        raise RuntimeError("Google event update failed")
    return _linked_google_event_from_response(response)


async def delete_linked_google_event(
    access_token: str, calendar_id: str, event_id: str, *, etag: str
) -> None:
    async with httpx.AsyncClient(timeout=GOOGLE_CALENDAR_TIMEOUT_SECONDS) as client:
        response = await client.delete(
            _calendar_event_endpoint(calendar_id, event_id),
            headers={"Authorization": f"Bearer {access_token}", "If-Match": etag},
            params={"sendUpdates": "all"},
        )
    if response.status_code == 412:
        raise GoogleEventConflict("Google event changed")
    if response.status_code in {404, 410}:
        raise GoogleEventConflict("Google event disappeared during deletion")
    if response.status_code not in {200, 204}:
        raise RuntimeError("Google event deletion failed")


async def list_user_google_calendar_ids(
    db: Session,
    user_id: UUID,
) -> list[str]:
    """
    List calendar IDs accessible to the connected user.

    Returns an empty list if Google Calendar is not connected/token is unavailable.
    """
    integration = oauth_service.get_user_integration(db, user_id, "google_calendar")
    if not integration:
        return []

    access_token = await get_google_access_token(db, user_id)
    if not access_token:
        return []

    return await list_google_calendar_ids(access_token)


async def get_user_calendar_events_across_calendars(
    db: Session,
    user_id: UUID,
    time_min: datetime,
    time_max: datetime,
    calendar_ids: list[str] | None = None,
) -> CalendarEventsResult:
    """
    Fetch events across all visible calendars for a user.

    Falls back to `primary` if calendar discovery is unavailable.
    """
    integration = oauth_service.get_user_integration(db, user_id, "google_calendar")
    if not integration:
        return {
            "connected": False,
            "events": [],
            "error": "not_connected",
            "complete": False,
        }

    access_token = await get_google_access_token(db, user_id)
    if not access_token:
        return {
            "connected": False,
            "events": [],
            "error": "token_expired",
            "complete": False,
        }

    complete = True
    if calendar_ids:
        ids = calendar_ids
    else:
        try:
            ids = await list_google_calendar_ids(access_token)
        except Exception as exc:
            logger.warning(
                "Google Calendar discovery unavailable; using primary for read-only fetch "
                "error_type=%s",
                type(exc).__name__,
            )
            ids = ["primary"]
            complete = False
    if not ids:
        ids = ["primary"]

    events: list[CalendarEvent] = []
    seen_event_ids: set[str] = set()
    for calendar_id in ids:
        snapshot = await _fetch_google_events_snapshot(
            access_token=access_token,
            calendar_id=calendar_id,
            time_min=time_min,
            time_max=time_max,
        )
        complete = complete and snapshot["complete"]
        for event in snapshot["events"]:
            event_id = event.get("id")
            if not event_id or event_id in seen_event_ids:
                continue
            seen_event_ids.add(event_id)
            events.append(event)

    return {
        "connected": True,
        "events": events,
        "error": None if complete else "incomplete",
        "complete": complete,
    }


async def get_user_calendar_events(
    db: Session,
    user_id: UUID,
    time_min: datetime,
    time_max: datetime,
    calendar_id: str = "primary",
) -> CalendarEventsResult:
    """
    Convenience wrapper to fetch calendar events for a user.

    Returns connection state + events for UI handling.
    """
    integration = oauth_service.get_user_integration(db, user_id, "google_calendar")
    if not integration:
        return {
            "connected": False,
            "events": [],
            "error": "not_connected",
            "complete": False,
        }

    access_token = await get_google_access_token(db, user_id)
    if not access_token:
        return {
            "connected": False,
            "events": [],
            "error": "token_expired",
            "complete": False,
        }

    snapshot = await _fetch_google_events_snapshot(
        access_token=access_token,
        calendar_id=calendar_id,
        time_min=time_min,
        time_max=time_max,
    )
    return {
        "connected": True,
        "events": snapshot["events"],
        "error": None if snapshot["complete"] else "incomplete",
        "complete": snapshot["complete"],
    }


# =============================================================================
# Event Management (Write)
# =============================================================================


async def create_google_event(
    access_token: str,
    calendar_id: str,
    summary: str,
    start_time: datetime,
    end_time: datetime,
    description: str | None = None,
    location: str | None = None,
    attendee_emails: list[str] | None = None,
    timezone_name: str = "UTC",
) -> CalendarEvent | None:
    """
    Create a Google Calendar event.

    Returns the created event or None on failure.
    """
    event_body = {
        "summary": summary,
        "start": {
            "dateTime": start_time.isoformat(),
            "timeZone": timezone_name,
        },
        "end": {
            "dateTime": end_time.isoformat(),
            "timeZone": timezone_name,
        },
    }

    if description:
        event_body["description"] = description

    if location:
        event_body["location"] = location

    if attendee_emails:
        event_body["attendees"] = [{"email": e} for e in attendee_emails]

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                _calendar_events_endpoint(calendar_id),
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json=event_body,
                params={"sendUpdates": "all"} if attendee_emails else {},
            )

            if response.status_code in [200, 201]:
                data = response.json()
                return CalendarEvent(
                    id=data["id"],
                    summary=data.get("summary", ""),
                    start=datetime.fromisoformat(
                        data["start"].get("dateTime", "").replace("Z", "+00:00")
                    ),
                    end=datetime.fromisoformat(
                        data["end"].get("dateTime", "").replace("Z", "+00:00")
                    ),
                    html_link=data.get("htmlLink", ""),
                )
    except Exception as e:
        logger.error(
            "Google Calendar event creation failed for calendar=%s: %s",
            calendar_id,
            exception_summary(e),
        )

    return None


async def update_google_event(
    access_token: str,
    calendar_id: str,
    event_id: str,
    summary: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    description: str | None = None,
    location: str | None = None,
) -> CalendarEvent | None:
    """
    Update a Google Calendar event.

    Returns the updated event or None on failure.
    """
    # First get the current event
    try:
        async with httpx.AsyncClient() as client:
            get_response = await client.get(
                _calendar_event_endpoint(calendar_id, event_id),
                headers={"Authorization": f"Bearer {access_token}"},
            )

            if get_response.status_code != 200:
                return None

            event_body = get_response.json()

            # Update fields
            if summary:
                event_body["summary"] = summary
            if start_time:
                event_body["start"] = {
                    "dateTime": start_time.isoformat(),
                    "timeZone": "UTC",
                }
            if end_time:
                event_body["end"] = {
                    "dateTime": end_time.isoformat(),
                    "timeZone": "UTC",
                }
            if description is not None:
                event_body["description"] = description
            if location is not None:
                event_body["location"] = location

            # Update the event
            response = await client.put(
                _calendar_event_endpoint(calendar_id, event_id),
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json=event_body,
                params={"sendUpdates": "all"},
            )

            if response.status_code == 200:
                data = response.json()
                return CalendarEvent(
                    id=data["id"],
                    summary=data.get("summary", ""),
                    start=datetime.fromisoformat(
                        data["start"].get("dateTime", "").replace("Z", "+00:00")
                    ),
                    end=datetime.fromisoformat(
                        data["end"].get("dateTime", "").replace("Z", "+00:00")
                    ),
                    html_link=data.get("htmlLink", ""),
                )
    except Exception as e:
        logger.error(
            "Google Calendar event update failed for calendar=%s event=%s: %s",
            calendar_id,
            event_id,
            exception_summary(e),
        )

    return None


async def delete_google_event(
    access_token: str,
    calendar_id: str,
    event_id: str,
) -> bool:
    """
    Delete a Google Calendar event.

    Returns True on success, False on failure.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.delete(
                _calendar_event_endpoint(calendar_id, event_id),
                headers={"Authorization": f"Bearer {access_token}"},
                params={"sendUpdates": "all"},
            )
            return response.status_code in [200, 204, 410]  # 410 = already deleted
    except Exception as e:
        logger.error(
            "Google Calendar event deletion failed for calendar=%s event=%s: %s",
            calendar_id,
            event_id,
            exception_summary(e),
        )
        return False


# =============================================================================
# Helper Functions
# =============================================================================


async def create_appointment_event(
    db: Session,
    user_id: UUID,
    appointment_summary: str,
    start_time: datetime,
    end_time: datetime,
    client_email: str,
    description: str | None = None,
    location: str | None = None,
    timezone_name: str = "UTC",
) -> CalendarEvent | None:
    """
    Create a calendar event for an appointment.

    Convenience wrapper that gets the token and creates the event.
    Returns None if no Google Calendar integration or API failure.
    """
    access_token = await get_google_access_token(db, user_id)
    if not access_token:
        return None

    return await create_google_event(
        access_token=access_token,
        calendar_id="primary",  # User's primary calendar
        summary=appointment_summary,
        start_time=start_time,
        end_time=end_time,
        description=description,
        location=location,
        attendee_emails=[client_email],
        timezone_name=timezone_name,
    )


async def update_appointment_event(
    db: Session,
    user_id: UUID,
    event_id: str,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
) -> CalendarEvent | None:
    """Update an appointment's calendar event."""
    access_token = await get_google_access_token(db, user_id)
    if not access_token:
        return None

    return await update_google_event(
        access_token=access_token,
        calendar_id="primary",
        event_id=event_id,
        start_time=start_time,
        end_time=end_time,
    )


async def delete_appointment_event(
    db: Session,
    user_id: UUID,
    event_id: str,
) -> bool:
    """Delete an appointment's calendar event."""
    access_token = await get_google_access_token(db, user_id)
    if not access_token:
        return False

    return await delete_google_event(
        access_token=access_token,
        calendar_id="primary",
        event_id=event_id,
    )


# =============================================================================
# Google Meet Integration
# =============================================================================


class GoogleMeetResult(TypedDict):
    """Result of creating a Google Calendar event with Meet link."""

    event_id: str
    meet_url: str


def check_user_has_google_calendar(db: Session, user_id: UUID) -> bool:
    """Check if user has connected Google Calendar."""
    integration = oauth_service.get_user_integration(db, user_id, "google_calendar")
    return integration is not None


async def create_google_meet_link(
    access_token: str,
    calendar_id: str,
    summary: str,
    start_time: datetime,
    end_time: datetime,
    description: str = "",
    timezone_name: str = "America/Los_Angeles",
    attendee_emails: list[str] | None = None,
) -> GoogleMeetResult:
    """
    Create a Google Calendar event with automatic Meet link.

    Uses conferenceDataVersion=1 to request a Google Meet link be created.

    Args:
        access_token: User's Google OAuth access token
        calendar_id: Calendar ID (usually "primary")
        summary: Event title
        start_time: Event start time (UTC)
        end_time: Event end time (UTC)
        description: Event description
        timezone_name: Timezone for display
        attendee_emails: Optional list of attendee emails

    Returns:
        GoogleMeetResult with event_id and meet_url

    Raises:
        ValueError: If API call fails or no Meet link generated
    """
    event_body = {
        "summary": summary,
        "description": description,
        "start": {
            "dateTime": start_time.isoformat(),
            "timeZone": timezone_name,
        },
        "end": {
            "dateTime": end_time.isoformat(),
            "timeZone": timezone_name,
        },
        "conferenceData": {
            "createRequest": {
                "requestId": f"meet-{start_time.timestamp()}-{hash(summary) % 10000}",
                "conferenceSolutionKey": {"type": "hangoutsMeet"},
            }
        },
    }

    if attendee_emails:
        event_body["attendees"] = [{"email": e} for e in attendee_emails]

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                _calendar_events_endpoint(calendar_id),
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json=event_body,
                params={
                    "conferenceDataVersion": "1",
                    "sendUpdates": "all" if attendee_emails else "none",
                },
                timeout=30.0,
            )

            if response.status_code not in [200, 201]:
                logger.error(
                    "Google Calendar event creation failed: status=%s", response.status_code
                )
                raise ValueError(f"Failed to create Google Calendar event: {response.status_code}")

            data = response.json()

            # Extract Meet link from conferenceData
            conference_data = data.get("conferenceData", {})
            entry_points = conference_data.get("entryPoints", [])
            meet_url = None

            for entry in entry_points:
                if entry.get("entryPointType") == "video":
                    meet_url = entry.get("uri")
                    break

            if not meet_url:
                logger.warning("Google Calendar event response has no Meet link")
                raise ValueError("Google Meet link was not generated")

            return GoogleMeetResult(
                event_id=data["id"],
                meet_url=meet_url,
            )

    except httpx.HTTPError:
        logger.warning("Google Calendar event creation transport failed")
        raise ValueError("Failed to create Google Meet") from None


async def create_appointment_meet_link(
    db: Session,
    user_id: UUID,
    summary: str,
    start_time: datetime,
    end_time: datetime,
    client_email: str,
    description: str = "",
    timezone_name: str = "America/Los_Angeles",
) -> GoogleMeetResult:
    """
    Create a Google Calendar event with Meet link for an appointment.

    Convenience wrapper that gets the token and creates the event with Meet.

    Raises:
        ValueError: If no Google Calendar integration or API failure
    """
    access_token = await get_google_access_token(db, user_id)
    if not access_token:
        raise ValueError(
            "Google Calendar not connected. Please connect in Settings → Integrations."
        )

    return await create_google_meet_link(
        access_token=access_token,
        calendar_id="primary",
        summary=summary,
        start_time=start_time,
        end_time=end_time,
        description=description,
        timezone_name=timezone_name,
        attendee_emails=[client_email],
    )
