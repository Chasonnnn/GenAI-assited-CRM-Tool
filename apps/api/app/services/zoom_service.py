"""Zoom integration service.

Handles Zoom meeting creation and management using the Zoom API.
Uses OAuth tokens stored per-user in UserIntegration table.
"""

import logging
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.safe_errors import exception_summary
from app.db.enums import EntityType, OwnerType, TaskType
from app.db.models import Task
from app.db.models import ZoomMeeting as ZoomMeetingModel
from app.schemas.auth import UserSession
from app.services import oauth_service
from app.services.http_service import request_with_retries

logger = logging.getLogger(__name__)

ZOOM_API_BASE = "https://api.zoom.us/v2"


# ============================================================================
# Response Models
# ============================================================================


class ZoomMeeting(BaseModel):
    """Zoom meeting response."""

    id: int
    uuid: str
    topic: str
    start_time: str | None
    duration: int
    timezone: str
    join_url: str
    start_url: str
    password: str | None = None


class CreateMeetingResult(BaseModel):
    """Result of creating a Zoom meeting with note and meeting task."""

    meeting: ZoomMeeting
    note_id: uuid.UUID | None = None
    task_id: uuid.UUID | None = None


def _meeting_from_model(model: ZoomMeetingModel) -> ZoomMeeting:
    try:
        meeting_id = int(model.zoom_meeting_id)
    except TypeError, ValueError:
        meeting_id = 0

    return ZoomMeeting(
        id=meeting_id,
        uuid="",
        topic=model.topic,
        start_time=model.start_time.isoformat() if model.start_time else None,
        duration=model.duration,
        timezone=model.timezone,
        join_url=model.join_url,
        start_url=model.start_url,
        password=model.password,
    )


def _require_action(db: Session, session: UserSession, permission: str) -> None:
    from app.services import permission_service

    if not permission_service.check_permission(
        db, session.org_id, session.user_id, session.role.value, permission
    ):
        raise HTTPException(status_code=403, detail=f"Missing permission: {permission}")


def _require_retry_binding(
    db: Session,
    meeting: ZoomMeetingModel,
    user_id: uuid.UUID,
    entity_type: EntityType | str,
    entity_id: uuid.UUID,
) -> None:
    from app.services import permission_policy_service

    if not permission_policy_service.is_enabled(db, meeting.organization_id):
        return
    kind = entity_type.value if isinstance(entity_type, EntityType) else entity_type
    if meeting.user_id != user_id or getattr(meeting, f"{kind}_id") != entity_id:
        raise HTTPException(
            status_code=409, detail="Idempotency key belongs to a different meeting"
        )


def authorize_meeting_creation(
    db: Session,
    session: UserSession,
    entity_type: str,
    entity_id: uuid.UUID,
    *,
    idempotency_key: str | None = None,
) -> bool:
    from app.services import permission_policy_service, record_access_service

    if not permission_policy_service.is_enabled(db, session.org_id):
        return False
    _require_action(db, session, "manage_appointments")
    record_access_service.get_record_with_access(db, session, entity_type, entity_id)
    if idempotency_key:
        existing = (
            db.query(ZoomMeetingModel)
            .filter_by(organization_id=session.org_id, idempotency_key=idempotency_key)
            .first()
        )
        if existing:
            _require_retry_binding(db, existing, session.user_id, entity_type, entity_id)
    return True


def get_invite_meeting_with_access(
    db: Session,
    session: UserSession,
    meeting_id: int,
    *,
    surrogate_id: str | None = None,
) -> ZoomMeetingModel | None:
    from app.services import permission_policy_service, record_access_service

    if not permission_policy_service.is_enabled(db, session.org_id):
        return None
    _require_action(db, session, "send_email")
    meeting = (
        db.query(ZoomMeetingModel)
        .filter_by(organization_id=session.org_id, zoom_meeting_id=str(meeting_id))
        .order_by(ZoomMeetingModel.created_at.desc())
        .first()
    )
    if meeting is None or not (meeting.surrogate_id or meeting.intended_parent_id):
        raise HTTPException(status_code=404, detail="Meeting not found")
    for kind in ("surrogate", "intended_parent"):
        record_id = getattr(meeting, f"{kind}_id")
        if record_id:
            record_access_service.get_record_with_access(db, session, kind, record_id)
    if surrogate_id:
        try:
            supplied_surrogate_id = uuid.UUID(surrogate_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid surrogate ID") from exc
        if supplied_surrogate_id != meeting.surrogate_id:
            raise HTTPException(status_code=400, detail="Surrogate does not match the meeting")
    return meeting


def list_zoom_meetings(
    db: Session,
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    limit: int = 20,
) -> list[ZoomMeetingModel]:
    """List user's recent Zoom meetings."""
    return (
        db.query(ZoomMeetingModel)
        .filter(
            ZoomMeetingModel.organization_id == org_id,
            ZoomMeetingModel.user_id == user_id,
        )
        .order_by(ZoomMeetingModel.created_at.desc())
        .limit(min(limit, 50))
        .all()
    )


# ============================================================================
# Zoom API Functions
# ============================================================================


async def create_zoom_meeting(
    access_token: str,
    topic: str,
    start_time: datetime | None = None,
    duration: int = 30,
    timezone_name: str = "America/Los_Angeles",
    idempotency_key: str | None = None,
) -> ZoomMeeting:
    """Create a Zoom meeting using the Zoom API.

    Args:
        access_token: User's Zoom OAuth access token
        topic: Meeting topic/title
        start_time: When meeting starts (None = instant meeting)
        duration: Meeting duration in minutes
        timezone: Meeting timezone

    Returns:
        ZoomMeeting with join_url, start_url, etc.
    """
    # Build meeting payload
    meeting_data: dict[str, Any] = {
        "topic": topic,
        "type": 2 if start_time else 1,  # 1=instant, 2=scheduled
        "duration": duration,
        "timezone": timezone_name,
        "settings": {
            "host_video": True,
            "participant_video": True,
            "join_before_host": True,
            "mute_upon_entry": False,
            "waiting_room": False,
            "meeting_authentication": False,
        },
    }

    if start_time:
        # Zoom supports local time + separate timezone. Prefer sending local time without
        # an offset so Zoom displays it in the provided timezone.
        try:
            tz = ZoneInfo(timezone_name)
        except Exception:
            tz = UTC

        if start_time.tzinfo is None:
            local_dt = start_time.replace(tzinfo=tz)
        else:
            local_dt = start_time.astimezone(tz)

        meeting_data["start_time"] = local_dt.replace(tzinfo=None, microsecond=0).isoformat()

    async with httpx.AsyncClient() as client:

        async def request_fn():
            headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            }
            if idempotency_key:
                headers["X-Idempotency-Key"] = idempotency_key
            return await client.post(
                f"{ZOOM_API_BASE}/users/me/meetings",
                headers=headers,
                json=meeting_data,
                timeout=30.0,
            )

        response = await request_with_retries(request_fn)

    response.raise_for_status()
    data = response.json()

    return ZoomMeeting(
        id=data["id"],
        uuid=data["uuid"],
        topic=data["topic"],
        start_time=data.get("start_time"),
        duration=data.get("duration", duration),
        timezone=data.get("timezone", timezone_name),
        join_url=data["join_url"],
        start_url=data["start_url"],
        password=data.get("password"),
    )


async def delete_zoom_meeting(
    access_token: str,
    meeting_id: str,
) -> bool:
    """
    Delete a Zoom meeting.

    Args:
        access_token: User's Zoom OAuth access token
        meeting_id: Zoom meeting ID to delete

    Returns:
        True on success, False on failure
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.delete(
                f"{ZOOM_API_BASE}/meetings/{meeting_id}",
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=30.0,
            )

            # 204 = success, 404 = already deleted (treat as success)
            if response.status_code in [204, 404]:
                return True

            logger.warning(f"Failed to delete Zoom meeting {meeting_id}: {response.status_code}")
            return False

    except Exception as e:
        logger.error("Error deleting Zoom meeting %s: %s", meeting_id, exception_summary(e))
        return False


# ============================================================================
# High-Level Functions (with note/task creation)
# ============================================================================


async def get_user_zoom_token(
    db: Session,
    user_id: uuid.UUID,
) -> str:
    """Get user's Zoom access token, refreshing if expired.

    Raises ValueError if Zoom isn't connected or token refresh fails.
    """
    integration = oauth_service.get_user_integration(db, user_id, "zoom")
    if not integration:
        raise ValueError("Zoom not connected. Please connect in Settings → Integrations.")

    access_token = await oauth_service.get_access_token_async(db, user_id, "zoom")
    if not access_token:
        raise ValueError(
            "Zoom token expired or invalid. Please reconnect in Settings → Integrations."
        )

    return access_token


async def schedule_zoom_meeting(
    db: Session,
    user_id: uuid.UUID,
    org_id: uuid.UUID,
    entity_type: EntityType,
    entity_id: uuid.UUID,
    topic: str,
    start_time: datetime | None = None,
    timezone_name: str = "America/Los_Angeles",
    duration: int = 30,
    contact_name: str | None = None,
    idempotency_key: str | None = None,
) -> CreateMeetingResult:
    """Schedule a Zoom meeting and add note + meeting task.

    Args:
        db: Database session
        user_id: User scheduling the meeting
        org_id: Organization ID
        entity_type: SURROGATE or INTENDED_PARENT
        entity_id: ID of the surrogate or intended parent
        topic: Meeting topic
        start_time: When meeting starts (None = instant)
        duration: Duration in minutes
        contact_name: Name of person meeting is with (for note)

    Returns:
        CreateMeetingResult with meeting details and note/task IDs
    """
    if idempotency_key:
        existing = (
            db.query(ZoomMeetingModel)
            .filter(
                ZoomMeetingModel.organization_id == org_id,
                ZoomMeetingModel.idempotency_key == idempotency_key,
            )
            .first()
        )
        if existing:
            _require_retry_binding(db, existing, user_id, entity_type, entity_id)
            return CreateMeetingResult(
                meeting=_meeting_from_model(existing),
                note_id=None,
                task_id=None,
            )

    # Get user's Zoom token
    access_token = await get_user_zoom_token(db, user_id)

    # Create the Zoom meeting
    meeting = await create_zoom_meeting(
        access_token=access_token,
        topic=topic,
        start_time=start_time,
        duration=duration,
        timezone_name=timezone_name,
        idempotency_key=idempotency_key,
    )

    meeting_start_time = None
    if meeting.start_time:
        try:
            meeting_start_time = datetime.fromisoformat(meeting.start_time.replace("Z", "+00:00"))
        except ValueError:
            meeting_start_time = start_time

    # Build note content
    from html import escape

    from app.services import note_service

    display_dt: datetime
    if start_time:
        if start_time.tzinfo is None:
            try:
                display_dt = start_time.replace(tzinfo=ZoneInfo(timezone_name))
            except Exception:
                display_dt = start_time.replace(tzinfo=UTC)
        else:
            try:
                display_dt = start_time.astimezone(ZoneInfo(timezone_name))
            except Exception:
                display_dt = start_time.astimezone(UTC)
    else:
        try:
            display_dt = datetime.now(ZoneInfo(timezone_name))
        except Exception:
            display_dt = datetime.now(UTC)

    end_dt = display_dt + timedelta(minutes=duration)
    time_str = f"{display_dt.strftime('%B %d, %Y %I:%M %p %Z')} – {end_dt.strftime('%I:%M %p %Z')} ({duration} min)"
    join_url = escape(meeting.join_url)
    safe_topic = escape(topic)

    note_content = (
        "<p>📹 <strong>Zoom Meeting Scheduled</strong></p>"
        f"<p><strong>Topic:</strong> {safe_topic}<br/>"
        f"<strong>Time:</strong> {escape(time_str)}<br/>"
        f"<strong>Duration:</strong> {duration} minutes</p>"
        f'<p><strong>Join Link:</strong> <a href="{join_url}" target="_blank">{join_url}</a></p>'
    )
    if meeting.password:
        note_content += f"<p><strong>Password:</strong> {escape(meeting.password)}</p>"
    if contact_name:
        note_content += f"<p><strong>With:</strong> {escape(contact_name)}</p>"

    note = note_service.create_note(
        db=db,
        org_id=org_id,
        entity_type=entity_type,
        entity_id=entity_id,
        content=note_content,
        author_id=user_id,
        commit=False,
        emit_events=False,
    )

    # Always create a meeting task aligned with the scheduled time + duration.
    task = Task(
        organization_id=org_id,
        title=f"Zoom Meeting: {topic}",
        description=f"{time_str}\nJoin link: {meeting.join_url}",
        task_type=TaskType.MEETING.value,
        due_date=display_dt.date(),
        due_time=display_dt.time().replace(tzinfo=None, second=0, microsecond=0),
        duration_minutes=duration,
        owner_type=OwnerType.USER.value,
        owner_id=user_id,
        created_by_user_id=user_id,
        surrogate_id=entity_id if entity_type == EntityType.SURROGATE else None,
        intended_parent_id=entity_id if entity_type == EntityType.INTENDED_PARENT else None,
    )
    db.add(task)
    db.flush()
    task_id = task.id

    # Save meeting to zoom_meetings table for history
    zoom_meeting_record = ZoomMeetingModel(
        organization_id=org_id,
        user_id=user_id,
        surrogate_id=entity_id if entity_type == EntityType.SURROGATE else None,
        intended_parent_id=entity_id if entity_type == EntityType.INTENDED_PARENT else None,
        zoom_meeting_id=str(meeting.id),
        idempotency_key=idempotency_key,
        topic=meeting.topic,
        start_time=meeting_start_time,
        duration=duration,
        timezone=meeting.timezone or timezone_name,
        join_url=meeting.join_url,
        start_url=meeting.start_url,
        password=meeting.password,
    )
    db.add(zoom_meeting_record)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if idempotency_key:
            existing = (
                db.query(ZoomMeetingModel)
                .filter(
                    ZoomMeetingModel.organization_id == org_id,
                    ZoomMeetingModel.idempotency_key == idempotency_key,
                )
                .first()
            )
            if existing:
                _require_retry_binding(db, existing, user_id, entity_type, entity_id)
                return CreateMeetingResult(
                    meeting=_meeting_from_model(existing),
                    note_id=None,
                    task_id=None,
                )
        raise

    db.refresh(note)

    return CreateMeetingResult(
        meeting=meeting,
        note_id=note.id,
        task_id=task_id,
    )


def check_user_has_zoom(db: Session, user_id: uuid.UUID) -> bool:
    """Check if user has connected Zoom."""
    integration = oauth_service.get_user_integration(db, user_id, "zoom")
    return integration is not None


# ============================================================================
# Email Invite Template
# ============================================================================

ZOOM_TEMPLATE_NAME = "Zoom Meeting Invite"

DEFAULT_ZOOM_TEMPLATE_SUBJECT = "Meeting Scheduled: {{topic}}"
DEFAULT_ZOOM_TEMPLATE_BODY = """Hi {{contact_name}},

I've scheduled a Zoom meeting for us:

📅 **{{topic}}**
🕐 **Time:** {{meeting_time}}
⏱️ **Duration:** {{duration}} minutes

🔗 **Join the meeting:**
{{meeting_link}}

{{password_line}}

Looking forward to speaking with you!

Best regards,
{{host_name}}
"""


def get_or_create_zoom_template(
    db: Session,
    org_id: uuid.UUID,
    user_id: uuid.UUID,
) -> uuid.UUID:
    """Get the Zoom meeting invite template, creating if it doesn't exist.

    Returns the template ID.
    """
    from app.services import email_service

    # Check if template exists
    template = email_service.get_template_by_name(db, ZOOM_TEMPLATE_NAME, org_id)
    if template:
        return template.id

    # Create default template
    template = email_service.create_template(
        db=db,
        org_id=org_id,
        user_id=user_id,
        name=ZOOM_TEMPLATE_NAME,
        subject=DEFAULT_ZOOM_TEMPLATE_SUBJECT,
        body=DEFAULT_ZOOM_TEMPLATE_BODY,
    )
    return template.id


def send_meeting_invite(
    db: Session,
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    recipient_email: str,
    meeting: ZoomMeeting,
    contact_name: str,
    host_name: str,
    surrogate_id: uuid.UUID | None = None,
) -> uuid.UUID | None:
    """Send a Zoom meeting invite email using the org's template.

    Returns the email_log ID or None if template not found.
    """
    from app.services import email_service

    # Get or create template
    template_id = get_or_create_zoom_template(db, org_id, user_id)

    # Build variables
    time_str = meeting.start_time if meeting.start_time else "Instant meeting"
    password_line = f"🔒 **Password:** {meeting.password}" if meeting.password else ""
    variables = {
        "topic": meeting.topic,
        "meeting_link": meeting.join_url,
        "meeting_time": time_str,
        "duration": str(meeting.duration),
        "password": meeting.password or "",
        "password_line": password_line,
        "contact_name": contact_name,
        "host_name": host_name,
    }

    # Send via template
    result = email_service.send_from_template(
        db=db,
        org_id=org_id,
        template_id=template_id,
        recipient_email=recipient_email,
        variables=variables,
        surrogate_id=surrogate_id,
    )

    if result:
        email_log, _ = result
        return email_log.id
    return None
