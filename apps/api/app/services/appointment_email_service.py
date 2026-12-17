"""Appointment Email Service - Email notifications for appointment system.

Provides:
- HTML email templates for all appointment notification types
- Variable building for appointment context
- Functions to send appointment notifications via the email queue
"""

import itertools
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.safe_errors import safe_error_text
from app.db.enums import (
    AppointmentEmailType,
    AppointmentStatus,
    EmailDeliveryStatus,
    EmailStatus,
)
from app.db.models import (
    Appointment,
    AppointmentEmailLog,
    AppointmentType,
    EmailDelivery,
    EmailLog,
    EmailTemplate,
    Organization,
    User,
)
from app.schemas.appointment import AppointmentClientMessage
from app.services import appointment_service, email_service, org_service
from app.services.appointment_service import log_appointment_email

# =============================================================================
# Email Template Definitions
# =============================================================================

# Each client email falls back to one org template, found by system key so that an admin can
# rename and edit it in the template library.
SCHEDULING_TEMPLATE_SYSTEM_KEYS: dict[AppointmentEmailType, str] = {
    email_type: f"scheduling_{email_type.value}" for email_type in AppointmentEmailType
}


# Default templates (created on first use if not exists)
DEFAULT_TEMPLATES: dict[AppointmentEmailType, dict[str, str]] = {
    AppointmentEmailType.REQUEST_RECEIVED: {
        "name": "Booking Request Received",
        "subject": "Appointment Request Received - {{appointment_type}}",
        "body": """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); padding: 30px; border-radius: 12px 12px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 24px;">Appointment Request Received</h1>
    </div>
    <div style="background: #f9fafb; padding: 30px; border-radius: 0 0 12px 12px; border: 1px solid #e5e7eb; border-top: none;">
        <p>Hello {{client_name}},</p>
        <p>Thank you for requesting an appointment. Your request has been submitted and is pending approval.</p>
        
        <div style="background: white; border-radius: 8px; padding: 20px; margin: 20px 0; border: 1px solid #e5e7eb;">
            <h3 style="margin-top: 0; color: #6366f1;">Appointment Details</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <tr><td style="padding: 8px 0; color: #6b7280;">Type:</td><td style="padding: 8px 0;"><strong>{{appointment_type}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Date:</td><td style="padding: 8px 0;"><strong>{{scheduled_date}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Time:</td><td style="padding: 8px 0;"><strong>{{scheduled_time}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Duration:</td><td style="padding: 8px 0;"><strong>{{duration}} minutes</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Meeting Mode:</td><td style="padding: 8px 0;"><strong>{{meeting_mode}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Location:</td><td style="padding: 8px 0;"><strong>{{meeting_location}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Dial-in:</td><td style="padding: 8px 0;"><strong>{{dial_in_number}}</strong></td></tr>
            </table>
        </div>
        
        <p style="color: #6b7280; font-size: 14px;">You will receive another email once your appointment is confirmed.</p>
        
        <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 30px 0;">
        <p style="color: #9ca3af; font-size: 12px; margin: 0;">
            {{org_name}}<br>
            This is an automated message. Please do not reply directly to this email.
        </p>
    </div>
</body>
</html>""",
    },
    AppointmentEmailType.CONFIRMED: {
        "name": "Booking Confirmed",
        "subject": "Appointment Confirmed - {{appointment_type}} on {{scheduled_date}}",
        "body": """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #10b981 0%, #059669 100%); padding: 30px; border-radius: 12px 12px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 24px;">✓ Appointment Confirmed</h1>
    </div>
    <div style="background: #f9fafb; padding: 30px; border-radius: 0 0 12px 12px; border: 1px solid #e5e7eb; border-top: none;">
        <p>Hello {{client_name}},</p>
        <p>Great news! Your appointment has been confirmed. We look forward to meeting with you.</p>
        
        <div style="background: white; border-radius: 8px; padding: 20px; margin: 20px 0; border: 1px solid #e5e7eb;">
            <h3 style="margin-top: 0; color: #10b981;">Confirmed Details</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <tr><td style="padding: 8px 0; color: #6b7280;">Type:</td><td style="padding: 8px 0;"><strong>{{appointment_type}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Date:</td><td style="padding: 8px 0;"><strong>{{scheduled_date}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Time:</td><td style="padding: 8px 0;"><strong>{{scheduled_time}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Duration:</td><td style="padding: 8px 0;"><strong>{{duration}} minutes</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Meeting Mode:</td><td style="padding: 8px 0;"><strong>{{meeting_mode}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Location:</td><td style="padding: 8px 0;"><strong>{{meeting_location}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Dial-in:</td><td style="padding: 8px 0;"><strong>{{dial_in_number}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">With:</td><td style="padding: 8px 0;"><strong>{{staff_name}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Join Zoom:</td><td style="padding: 8px 0;"><a href="{{zoom_join_url}}" style="color: #2563eb; text-decoration: none;">{{zoom_join_url}}</a></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Join Google Meet:</td><td style="padding: 8px 0;"><a href="{{google_meet_url}}" style="color: #2563eb; text-decoration: none;">{{google_meet_url}}</a></td></tr>
            </table>
        </div>
        
        <div style="margin: 25px 0; text-align: center;">
            <a href="{{manage_url}}" style="display: inline-block; padding: 12px 24px; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Manage Appointment</a>
        </div>
        
        <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 30px 0;">
        <p style="color: #9ca3af; font-size: 12px; margin: 0;">
            {{org_name}}<br>
            This is an automated message. Please do not reply directly to this email.
        </p>
    </div>
</body>
</html>""",
    },
    AppointmentEmailType.RESCHEDULED: {
        "name": "Booking Rescheduled",
        "subject": "Appointment Rescheduled - {{appointment_type}}",
        "body": """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); padding: 30px; border-radius: 12px 12px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 24px;">📅 Appointment Rescheduled</h1>
    </div>
    <div style="background: #f9fafb; padding: 30px; border-radius: 0 0 12px 12px; border: 1px solid #e5e7eb; border-top: none;">
        <p>Hello {{client_name}},</p>
        <p>Your appointment has been rescheduled to a new date and time.</p>
        
        <div style="display: flex; gap: 20px; margin: 20px 0;">
            <div style="flex: 1; background: #fee2e2; border-radius: 8px; padding: 15px; border: 1px solid #fecaca;">
                <p style="margin: 0 0 5px 0; color: #991b1b; font-size: 12px; font-weight: 600;">PREVIOUS</p>
                <p style="margin: 0; text-decoration: line-through; color: #6b7280;">{{old_scheduled_date}}<br>{{old_scheduled_time}}</p>
            </div>
            <div style="flex: 1; background: #dcfce7; border-radius: 8px; padding: 15px; border: 1px solid #bbf7d0;">
                <p style="margin: 0 0 5px 0; color: #166534; font-size: 12px; font-weight: 600;">NEW</p>
                <p style="margin: 0; color: #166534; font-weight: bold;">{{scheduled_date}}<br>{{scheduled_time}}</p>
            </div>
        </div>
        
        <div style="background: white; border-radius: 8px; padding: 20px; margin: 20px 0; border: 1px solid #e5e7eb;">
            <h3 style="margin-top: 0; color: #f59e0b;">Updated Details</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <tr><td style="padding: 8px 0; color: #6b7280;">Type:</td><td style="padding: 8px 0;"><strong>{{appointment_type}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">New Date:</td><td style="padding: 8px 0;"><strong>{{scheduled_date}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">New Time:</td><td style="padding: 8px 0;"><strong>{{scheduled_time}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Duration:</td><td style="padding: 8px 0;"><strong>{{duration}} minutes</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Meeting Mode:</td><td style="padding: 8px 0;"><strong>{{meeting_mode}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Location:</td><td style="padding: 8px 0;"><strong>{{meeting_location}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Dial-in:</td><td style="padding: 8px 0;"><strong>{{dial_in_number}}</strong></td></tr>
            </table>
        </div>
        
        <div style="margin: 25px 0; text-align: center;">
            <a href="{{manage_url}}" style="display: inline-block; padding: 12px 24px; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Manage Appointment</a>
        </div>
        
        <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 30px 0;">
        <p style="color: #9ca3af; font-size: 12px; margin: 0;">
            {{org_name}}<br>
            This is an automated message. Please do not reply directly to this email.
        </p>
    </div>
</body>
</html>""",
    },
    AppointmentEmailType.CANCELLED: {
        "name": "Booking Cancelled",
        "subject": "Appointment Cancelled - {{appointment_type}}",
        "body": """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%); padding: 30px; border-radius: 12px 12px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 24px;">Appointment Cancelled</h1>
    </div>
    <div style="background: #f9fafb; padding: 30px; border-radius: 0 0 12px 12px; border: 1px solid #e5e7eb; border-top: none;">
        <p>Hello {{client_name}},</p>
        <p>Your appointment has been cancelled.</p>
        
        <div style="background: white; border-radius: 8px; padding: 20px; margin: 20px 0; border: 1px solid #e5e7eb;">
            <h3 style="margin-top: 0; color: #ef4444;">Cancelled Appointment</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <tr><td style="padding: 8px 0; color: #6b7280;">Type:</td><td style="padding: 8px 0;"><strong>{{appointment_type}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Was Scheduled:</td><td style="padding: 8px 0;"><strong>{{scheduled_date}} at {{scheduled_time}}</strong></td></tr>
            </table>
        </div>
        
        <p>If you would like to book a new appointment, please contact us.</p>
        
        <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 30px 0;">
        <p style="color: #9ca3af; font-size: 12px; margin: 0;">
            {{org_name}}<br>
            This is an automated message. Please do not reply directly to this email.
        </p>
    </div>
</body>
</html>""",
    },
    AppointmentEmailType.REMINDER: {
        "name": "Booking Reminder",
        "subject": "Reminder: {{appointment_type}} Tomorrow at {{scheduled_time}}",
        "body": """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%); padding: 30px; border-radius: 12px 12px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 24px;">⏰ Appointment Reminder</h1>
    </div>
    <div style="background: #f9fafb; padding: 30px; border-radius: 0 0 12px 12px; border: 1px solid #e5e7eb; border-top: none;">
        <p>Hello {{client_name}},</p>
        <p>This is a friendly reminder about your upcoming appointment.</p>
        
        <div style="background: #eff6ff; border-radius: 8px; padding: 20px; margin: 20px 0; border: 1px solid #bfdbfe;">
            <h3 style="margin-top: 0; color: #1d4ed8;">📅 Tomorrow</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <tr><td style="padding: 8px 0; color: #6b7280;">Type:</td><td style="padding: 8px 0;"><strong>{{appointment_type}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Date:</td><td style="padding: 8px 0;"><strong>{{scheduled_date}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Time:</td><td style="padding: 8px 0;"><strong>{{scheduled_time}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Duration:</td><td style="padding: 8px 0;"><strong>{{duration}} minutes</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">With:</td><td style="padding: 8px 0;"><strong>{{staff_name}}</strong></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Join Zoom:</td><td style="padding: 8px 0;"><a href="{{zoom_join_url}}" style="color: #2563eb; text-decoration: none;">{{zoom_join_url}}</a></td></tr>
                <tr><td style="padding: 8px 0; color: #6b7280;">Join Google Meet:</td><td style="padding: 8px 0;"><a href="{{google_meet_url}}" style="color: #2563eb; text-decoration: none;">{{google_meet_url}}</a></td></tr>
            </table>
        </div>
        
        <div style="margin: 25px 0; text-align: center;">
            <a href="{{manage_url}}" style="display: inline-block; padding: 12px 24px; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Manage Appointment</a>
        </div>
        
        <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 30px 0;">
        <p style="color: #9ca3af; font-size: 12px; margin: 0;">
            {{org_name}}<br>
            This is an automated message. Please do not reply directly to this email.
        </p>
    </div>
</body>
</html>""",
    },
}


# =============================================================================
# Variable Building
# =============================================================================

MEETING_MODE_DISPLAY = {
    "zoom": "Zoom Video Call",
    "google_meet": "Google Meet",
    "phone": "Phone Call",
    "in_person": "In-Person Meeting",
}


def build_appointment_variables(
    appointment: Appointment,
    org: Organization,
    staff: User,
    base_url: str = "",
    old_start: datetime | None = None,
) -> dict[str, str]:
    """Build template variables for an appointment context."""
    from app.services import media_service

    # Format dates in client's timezone (fall back to Pacific if invalid)
    client_tz_name = appointment.client_timezone or "America/Los_Angeles"
    try:
        client_tz = ZoneInfo(client_tz_name)
    except Exception:
        client_tz = ZoneInfo("America/Los_Angeles")

    # Convert UTC time to client's timezone for display
    scheduled_start = appointment.scheduled_start
    if scheduled_start:
        scheduled_start_local = scheduled_start.astimezone(client_tz)
    else:
        scheduled_start_local = None

    manage_token = appointment.reschedule_token or appointment.cancel_token
    manage_url = (
        f"{base_url}/book/self-service/{appointment.organization_id}/manage/{manage_token}"
        if manage_token
        else ""
    )
    reschedule_url = (
        f"{base_url}/book/self-service/{appointment.organization_id}/reschedule/{appointment.reschedule_token}"
        if appointment.reschedule_token
        else manage_url
    )
    cancel_url = (
        f"{base_url}/book/self-service/{appointment.organization_id}/cancel/{appointment.cancel_token}"
        if appointment.cancel_token
        else manage_url
    )

    variables = {
        # Client info
        "client_name": appointment.client_name or "",
        "client_email": appointment.client_email or "",
        "client_phone": appointment.client_phone or "",
        # Appointment info
        "appointment_type": appointment.appointment_type.name
        if appointment.appointment_type
        else "",
        "scheduled_date": scheduled_start_local.strftime("%A, %B %d, %Y")
        if scheduled_start_local
        else "",
        "scheduled_time": scheduled_start_local.strftime("%I:%M %p %Z")
        if scheduled_start_local
        else "",
        "duration": str(appointment.duration_minutes or 0),
        "meeting_mode": MEETING_MODE_DISPLAY.get(
            appointment.meeting_mode or "", appointment.meeting_mode or ""
        ),
        "meeting_location": appointment.meeting_location or "",
        "dial_in_number": appointment.dial_in_number or "",
        # Staff info
        "staff_name": staff.display_name if staff else "",
        "staff_email": staff.email if staff else "",
        # Org info
        "org_name": org_service.get_org_display_name(org) if org else "",
        "org_logo_url": media_service.email_logo_url(org),
        # Links - unified manage URL plus direct links for compatibility templates.
        "manage_url": manage_url,
        "reschedule_url": reschedule_url,
        "cancel_url": cancel_url,
        "appointment_manage_url": manage_url,
        "appointment_reschedule_url": reschedule_url,
        "appointment_cancel_url": cancel_url,
        # Meeting links (if available)
        "zoom_join_url": appointment.zoom_join_url or "",
        "zoom_meeting_id": appointment.zoom_meeting_id or "",
        "google_meet_url": appointment.google_meet_url or "",
        # Cancellation
        "cancellation_reason": appointment.cancellation_reason or "",
        # Client notes
        "client_notes": appointment.client_notes or "",
    }

    # Old time for reschedule emails (also convert to client timezone)
    if old_start:
        old_start_local = old_start.astimezone(client_tz)
        variables["old_scheduled_date"] = old_start_local.strftime("%A, %B %d, %Y")
        variables["old_scheduled_time"] = old_start_local.strftime("%I:%M %p %Z")

    return variables


# =============================================================================
# Template Management
# =============================================================================


def get_or_create_template(
    db: Session,
    org_id: UUID,
    user_id: UUID,
    email_type: AppointmentEmailType,
    *,
    commit: bool = True,
) -> UUID | None:
    """Get or create the template for an appointment email type."""
    system_key = SCHEDULING_TEMPLATE_SYSTEM_KEYS[email_type]
    template = db.scalar(
        select(EmailTemplate)
        .where(
            EmailTemplate.organization_id == org_id,
            EmailTemplate.scope == "org",
            EmailTemplate.system_key == system_key,
        )
        .order_by(EmailTemplate.created_at)
        .limit(1)
    )

    if template:
        return template.id

    # Create default template
    default = DEFAULT_TEMPLATES.get(email_type)
    if not default:
        return None

    # Org templates may already use the readable name; the system key still identifies this one.
    taken = set(
        db.scalars(
            select(EmailTemplate.name).where(
                EmailTemplate.organization_id == org_id,
                EmailTemplate.scope == "org",
                EmailTemplate.name.startswith(default["name"], autoescape=True),
            )
        )
    )
    candidates = itertools.chain(
        (default["name"], f"{default['name']} (Scheduling)"),
        (f"{default['name']} (Scheduling {n})" for n in itertools.count(2)),
    )
    name = next(candidate for candidate in candidates if candidate not in taken)

    template = email_service.create_template(
        db=db,
        org_id=org_id,
        user_id=user_id,
        name=name,
        subject=default["subject"],
        body=default["body"],
        system_key=system_key,
        commit=commit,
    )
    return template.id


# =============================================================================
# Email Sending
# =============================================================================


def _client_message(
    db: Session, appointment: Appointment, email_type: AppointmentEmailType
) -> AppointmentClientMessage:
    appointment_type = None
    if appointment.appointment_type_id is not None:
        appointment_type = (
            db.query(AppointmentType)
            .filter(
                AppointmentType.id == appointment.appointment_type_id,
                AppointmentType.organization_id == appointment.organization_id,
            )
            .one_or_none()
        )
    settings = appointment_service.client_message_settings(appointment_type)
    return getattr(settings, email_type.value)


def _utc_occurrence_marker(value: datetime | None) -> str:
    if value is None:
        return "unspecified"
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat(timespec="microseconds")


def _appointment_email_occurrence_key(
    appointment: Appointment,
    email_type: AppointmentEmailType,
    *,
    old_start: datetime | None,
    schedule_at: datetime | None,
) -> str:
    """Build a stable key for one business-level appointment notification."""
    if email_type is AppointmentEmailType.REQUEST_RECEIVED:
        marker = (
            f"{_utc_occurrence_marker(appointment.created_at)}-at-"
            f"{_utc_occurrence_marker(appointment.scheduled_start)}"
        )
    elif email_type is AppointmentEmailType.CONFIRMED:
        marker = (
            f"{_utc_occurrence_marker(appointment.approved_at)}-at-"
            f"{_utc_occurrence_marker(appointment.scheduled_start)}"
        )
    elif email_type is AppointmentEmailType.RESCHEDULED:
        marker = (
            f"{_utc_occurrence_marker(old_start)}-to-"
            f"{_utc_occurrence_marker(appointment.scheduled_start)}"
        )
    elif email_type is AppointmentEmailType.CANCELLED:
        marker = _utc_occurrence_marker(appointment.cancelled_at)
    else:
        marker = _utc_occurrence_marker(schedule_at or appointment.scheduled_start)
    return f"appointment-email/{appointment.id}/{email_type.value}/{marker}"


def _appointment_email_occurrence_is_current(
    appointment_log: AppointmentEmailLog,
    appointment: Appointment,
    delivery: EmailDelivery,
) -> bool:
    try:
        email_type = AppointmentEmailType(appointment_log.email_type)
    except ValueError:
        return False

    if email_type is AppointmentEmailType.RESCHEDULED:
        return appointment_log.occurrence_key.endswith(
            f"-to-{_utc_occurrence_marker(appointment.scheduled_start)}"
        )
    if email_type is AppointmentEmailType.REMINDER:
        expected_key = _appointment_email_occurrence_key(
            appointment,
            email_type,
            old_start=None,
            schedule_at=delivery.run_at,
        )
    else:
        expected_key = _appointment_email_occurrence_key(
            appointment,
            email_type,
            old_start=None,
            schedule_at=None,
        )
    return appointment_log.occurrence_key == expected_key


def send_appointment_email(
    db: Session,
    appointment: Appointment,
    email_type: AppointmentEmailType,
    base_url: str = "",
    old_start: datetime | None = None,
    schedule_at: datetime | None = None,
    *,
    commit: bool = True,
) -> AppointmentEmailLog | None:
    """
    Send an appointment notification email.

    Creates or reuses templates, builds variables, queues the email,
    and logs it in AppointmentEmailLog.
    """
    # Get org and staff
    org = db.query(Organization).filter(Organization.id == appointment.organization_id).first()
    staff = db.query(User).filter(User.id == appointment.user_id).first()

    if not org or not staff:
        return None

    message = _client_message(db, appointment, email_type)
    if not message.enabled:
        return None

    # The type's chosen template; a deactivated one falls back to the org default.
    template_id = None
    if message.template_id is not None:
        chosen = email_service.get_template(db, message.template_id, org.id)
        if chosen is not None and chosen.is_active:
            template_id = chosen.id
    if template_id is None:
        template_id = get_or_create_template(
            db,
            org.id,
            staff.id,
            email_type,
            commit=commit,
        )
    if not template_id:
        return None

    # Build variables
    variables = build_appointment_variables(
        appointment=appointment,
        org=org,
        staff=staff,
        base_url=base_url,
        old_start=old_start,
    )

    # Get template for subject
    template = email_service.get_template(db, template_id, org.id)
    if not template or not template.is_active:
        return None

    subject, _ = email_service.render_template(template.subject, "", variables)

    occurrence_key = _appointment_email_occurrence_key(
        appointment,
        email_type,
        old_start=old_start,
        schedule_at=schedule_at,
    )
    existing = (
        db.query(AppointmentEmailLog)
        .filter(
            AppointmentEmailLog.organization_id == org.id,
            AppointmentEmailLog.occurrence_key == occurrence_key,
        )
        .first()
    )
    if existing is not None and existing.email_log_id is not None:
        return existing

    try:
        with db.begin_nested():
            appointment_log = existing or log_appointment_email(
                db=db,
                org_id=org.id,
                appointment_id=appointment.id,
                email_type=email_type.value,
                recipient_email=appointment.client_email,
                subject=subject,
                occurrence_key=occurrence_key,
                log_id=uuid4(),
                commit=False,
            )
            result = email_service.send_from_template(
                db=db,
                org_id=org.id,
                template_id=template_id,
                recipient_email=appointment.client_email,
                variables=variables,
                schedule_at=schedule_at,
                idempotency_key=occurrence_key,
                source_type="appointment_email",
                source_id=appointment_log.id,
                commit=False,
            )
            if result is None:
                raise RuntimeError("Appointment email template is unavailable")
            outbound_log, _delivery = result
            appointment_log.email_log_id = outbound_log.id
            appointment_log.status = outbound_log.status
            appointment_log.error = outbound_log.error
            db.flush()
        if commit:
            db.commit()
            db.refresh(appointment_log)
        return appointment_log
    except IntegrityError:
        if not commit:
            raise
        db.expire_all()
        concurrent = (
            db.query(AppointmentEmailLog)
            .filter(
                AppointmentEmailLog.organization_id == org.id,
                AppointmentEmailLog.occurrence_key == occurrence_key,
            )
            .one_or_none()
        )
        if concurrent is None:
            raise
        return concurrent
    except Exception as exc:
        if not commit and not isinstance(exc, email_service.EmailProviderConfigurationError):
            raise
        # Configuration/rendering failures are observable but do not make the
        # surrounding appointment mutation fail.
        failed_log = (
            db.query(AppointmentEmailLog)
            .filter(
                AppointmentEmailLog.organization_id == org.id,
                AppointmentEmailLog.occurrence_key == occurrence_key,
            )
            .one_or_none()
        )
        if failed_log is None:
            failed_log = log_appointment_email(
                db=db,
                org_id=org.id,
                appointment_id=appointment.id,
                email_type=email_type.value,
                recipient_email=appointment.client_email,
                subject=subject,
                occurrence_key=occurrence_key,
                log_id=uuid4(),
                commit=False,
            )
        failed_log.status = EmailStatus.FAILED.value
        failed_log.error = (
            "email_sender_unavailable"
            if isinstance(exc, email_service.EmailProviderConfigurationError)
            else safe_error_text(exc)
        )
        if commit:
            db.commit()
            db.refresh(failed_log)
        return failed_log


def schedule_reminder_email(
    db: Session,
    appointment: Appointment,
    base_url: str = "",
    hours_before: int = 24,
    *,
    commit: bool = True,
) -> AppointmentEmailLog | None:
    """Schedule a reminder email for hours_before the appointment."""
    if not appointment.scheduled_start:
        return None

    remind_at = appointment.scheduled_start - timedelta(hours=hours_before)

    # Don't schedule if reminder time is in the past
    if remind_at <= datetime.now(UTC):
        return None

    return send_appointment_email(
        db=db,
        appointment=appointment,
        email_type=AppointmentEmailType.REMINDER,
        base_url=base_url,
        schedule_at=remind_at,
        commit=commit,
    )


def cancel_queued_appointment_emails(
    db: Session,
    appointment: Appointment,
    *,
    reason_type: str,
    reason_message: str,
    email_types: tuple[AppointmentEmailType, ...] | None = None,
    keep_run_at: datetime | None = None,
    now: datetime | None = None,
    commit: bool = True,
) -> int:
    """Cancel selected unleased appointment notifications."""
    cancelled_at = now or datetime.now(UTC)
    query = (
        select(AppointmentEmailLog, EmailLog, EmailDelivery)
        .join(EmailLog, AppointmentEmailLog.email_log_id == EmailLog.id)
        .join(EmailDelivery, EmailDelivery.email_log_id == EmailLog.id)
        .where(
            AppointmentEmailLog.organization_id == appointment.organization_id,
            AppointmentEmailLog.appointment_id == appointment.id,
            EmailLog.organization_id == appointment.organization_id,
            EmailDelivery.organization_id == appointment.organization_id,
            EmailDelivery.status.in_(
                (
                    EmailDeliveryStatus.PENDING.value,
                    EmailDeliveryStatus.RETRY_SCHEDULED.value,
                )
            ),
        )
    )
    if email_types is not None:
        query = query.where(
            AppointmentEmailLog.email_type.in_(email_type.value for email_type in email_types)
        )
    if keep_run_at is not None:
        query = query.where(EmailDelivery.run_at != keep_run_at)
    bind = db.get_bind()
    if getattr(bind, "dialect", None) and bind.dialect.name == "postgresql":
        query = query.with_for_update(of=EmailDelivery)

    rows = db.execute(query).all()
    for appointment_log, email_log, delivery in rows:
        delivery.status = EmailDeliveryStatus.CANCELLED.value
        delivery.completed_at = cancelled_at
        delivery.last_error_type = reason_type
        delivery.last_error = reason_message
        delivery.lease_token = None
        delivery.lease_owner = None
        delivery.lease_expires_at = None
        email_log.status = EmailStatus.SKIPPED.value
        email_log.error = reason_message
        appointment_log.status = EmailStatus.SKIPPED.value
        appointment_log.sent_at = None
        appointment_log.external_message_id = None
        appointment_log.error = reason_message

    if commit:
        db.commit()
    else:
        db.flush()
    return len(rows)


def cancel_queued_reminders(
    db: Session,
    appointment: Appointment,
    *,
    reason_type: str,
    reason_message: str,
    keep_run_at: datetime | None = None,
    now: datetime | None = None,
    commit: bool = True,
) -> int:
    """Cancel unleased reminder deliveries that no longer match the appointment."""
    return cancel_queued_appointment_emails(
        db,
        appointment,
        reason_type=reason_type,
        reason_message=reason_message,
        email_types=(AppointmentEmailType.REMINDER,),
        keep_run_at=keep_run_at,
        now=now,
        commit=commit,
    )


def replace_reminder_after_reschedule(
    db: Session,
    appointment: Appointment,
    *,
    base_url: str,
    hours_before: int,
    commit: bool = True,
) -> AppointmentEmailLog | None:
    """Cancel stale unleased reminders and queue the current occurrence."""
    if not appointment.scheduled_start:
        return None
    replacement_run_at = appointment.scheduled_start - timedelta(hours=hours_before)
    cancel_queued_reminders(
        db,
        appointment,
        reason_type="appointment_rescheduled",
        reason_message="Appointment was rescheduled",
        keep_run_at=replacement_run_at,
        commit=False,
    )
    replacement = schedule_reminder_email(
        db,
        appointment,
        base_url=base_url,
        hours_before=hours_before,
        commit=commit,
    )
    if replacement is None and commit:
        db.commit()
    return replacement


def is_appointment_email_delivery_eligible(
    db: Session,
    organization_id: UUID,
    appointment_email_log_id: UUID,
) -> bool:
    """Fail closed when a leased notification no longer matches its appointment."""
    appointment_log = db.execute(
        select(AppointmentEmailLog).where(
            AppointmentEmailLog.id == appointment_email_log_id,
            AppointmentEmailLog.organization_id == organization_id,
        )
    ).scalar_one_or_none()
    if appointment_log is None or appointment_log.email_log_id is None:
        return False

    appointment_query = (
        select(Appointment)
        .where(
            Appointment.id == appointment_log.appointment_id,
            Appointment.organization_id == organization_id,
        )
        .execution_options(populate_existing=True)
    )
    delivery_query = (
        select(EmailDelivery)
        .where(
            EmailDelivery.email_log_id == appointment_log.email_log_id,
            EmailDelivery.organization_id == organization_id,
        )
        .execution_options(populate_existing=True)
    )
    bind = db.get_bind()
    if getattr(bind, "dialect", None) and bind.dialect.name == "postgresql":
        appointment_query = appointment_query.with_for_update()
        delivery_query = delivery_query.with_for_update()

    appointment = db.execute(appointment_query).scalar_one_or_none()
    if appointment is None:
        return False
    delivery = db.execute(delivery_query).scalar_one_or_none()
    if delivery is None or appointment_log.status != EmailStatus.PENDING.value:
        return False

    if not _appointment_email_occurrence_is_current(
        appointment_log,
        appointment,
        delivery,
    ):
        return False

    try:
        email_type = AppointmentEmailType(appointment_log.email_type)
    except ValueError:
        return False
    if not _client_message(db, appointment, email_type).enabled:
        return False

    if appointment_log.email_type == AppointmentEmailType.REQUEST_RECEIVED.value:
        return appointment.status == AppointmentStatus.PENDING.value
    if appointment_log.email_type == AppointmentEmailType.CONFIRMED.value:
        return appointment.status == AppointmentStatus.CONFIRMED.value
    if appointment_log.email_type == AppointmentEmailType.RESCHEDULED.value:
        return appointment.status in {
            AppointmentStatus.PENDING.value,
            AppointmentStatus.CONFIRMED.value,
        }
    if appointment_log.email_type == AppointmentEmailType.CANCELLED.value:
        return appointment.status == AppointmentStatus.CANCELLED.value
    if appointment_log.email_type != AppointmentEmailType.REMINDER.value:
        return False
    if (
        appointment.status != AppointmentStatus.CONFIRMED.value
        or appointment.appointment_type_id is None
    ):
        return False

    appointment_type = (
        db.query(AppointmentType)
        .filter(
            AppointmentType.id == appointment.appointment_type_id,
            AppointmentType.organization_id == organization_id,
        )
        .one_or_none()
    )
    if appointment_type is None or appointment_type.reminder_hours_before <= 0:
        return False

    expected_run_at = appointment.scheduled_start - timedelta(
        hours=appointment_type.reminder_hours_before
    )
    return delivery.run_at == expected_run_at


# =============================================================================
# Convenience Functions
# =============================================================================


def send_request_received(
    db: Session, appointment: Appointment, base_url: str = "", *, commit: bool = True
) -> AppointmentEmailLog | None:
    """Send 'request received' email to client."""
    return send_appointment_email(
        db, appointment, AppointmentEmailType.REQUEST_RECEIVED, base_url, commit=commit
    )


def send_confirmed(
    db: Session, appointment: Appointment, base_url: str = "", *, commit: bool = True
) -> AppointmentEmailLog | None:
    """Send confirmation email to client."""
    return send_appointment_email(
        db, appointment, AppointmentEmailType.CONFIRMED, base_url, commit=commit
    )


def send_rescheduled(
    db: Session,
    appointment: Appointment,
    old_start: datetime,
    base_url: str = "",
    *,
    commit: bool = True,
) -> AppointmentEmailLog | None:
    """Send reschedule notification to client."""
    return send_appointment_email(
        db,
        appointment,
        AppointmentEmailType.RESCHEDULED,
        base_url,
        old_start=old_start,
        commit=commit,
    )


def send_cancelled(
    db: Session, appointment: Appointment, base_url: str = "", *, commit: bool = True
) -> AppointmentEmailLog | None:
    """Send cancellation notification to client."""
    return send_appointment_email(
        db, appointment, AppointmentEmailType.CANCELLED, base_url, commit=commit
    )
