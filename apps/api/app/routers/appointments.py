"""Appointments router - API endpoints for appointment management.

Internal authenticated endpoints for staff to manage:
- Appointment types
- Availability rules and overrides
- Booking links
- Appointment approval/management
"""

from datetime import date, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import (
    get_current_session,
    get_db,
    require_csrf_header,
    require_permission,
)
from app.core.policies import POLICIES
from app.db.enums import MeetingMode
from app.schemas.appointment import (
    AppointmentCancel,
    AppointmentComplete,
    AppointmentLinkUpdate,
    AppointmentListResponse,
    AppointmentMutation,
    AppointmentRead,
    AppointmentReschedule,
    AppointmentStatusCounts,
    AppointmentSyncResolve,
    AppointmentTypeCreate,
    AppointmentTypeStaffRead,
    AppointmentTypeUpdate,
    AvailabilityOverrideCreate,
    AvailabilityOverrideRead,
    AvailabilityRuleRead,
    AvailabilityRulesSet,
    AvailableSlotsResponse,
    BookingLinkRead,
    PublicBookingPageRead,
    StaffAppointmentCreate,
    StaffInfoRead,
    TimeSlotRead,
)
from app.schemas.auth import UserSession
from app.services import (
    appointment_email_service,
    appointment_service,
    audit_service,
    media_service,
    org_service,
    scheduling_v2_service,
    user_service,
)
from app.services.calendar_binding_service import CalendarAvailabilityUnavailable
from app.utils.pagination import DEFAULT_PER_PAGE, MAX_PER_PAGE

router = APIRouter(
    dependencies=[Depends(require_permission(POLICIES["appointments"].default))],
    prefix="/appointments",
    tags=["appointments"],
)


# =============================================================================
# Helper Functions
# =============================================================================


def _type_to_read(appt_type) -> AppointmentTypeStaffRead:
    """Convert AppointmentType model to the owner's read schema."""
    return AppointmentTypeStaffRead(
        id=appt_type.id,
        user_id=appt_type.user_id,
        name=appt_type.name,
        slug=appt_type.slug,
        description=appt_type.description,
        duration_minutes=appt_type.duration_minutes,
        buffer_before_minutes=appt_type.buffer_before_minutes,
        buffer_after_minutes=appt_type.buffer_after_minutes,
        meeting_mode=appt_type.meeting_mode,
        meeting_modes=appt_type.meeting_modes or [appt_type.meeting_mode],
        meeting_location=appt_type.meeting_location,
        dial_in_number=appt_type.dial_in_number,
        auto_approve=appt_type.auto_approve,
        reminder_hours_before=appt_type.reminder_hours_before,
        client_messages=appointment_service.client_message_settings(appt_type),
        is_active=appt_type.is_active,
        created_at=appt_type.created_at,
        updated_at=appt_type.updated_at,
    )


def _rule_to_read(rule) -> AvailabilityRuleRead:
    """Convert AvailabilityRule model to read schema."""
    return AvailabilityRuleRead(
        id=rule.id,
        day_of_week=rule.day_of_week,
        start_time=rule.start_time,
        end_time=rule.end_time,
        timezone=rule.timezone,
    )


def _override_to_read(override) -> AvailabilityOverrideRead:
    """Convert AvailabilityOverride model to read schema."""
    return AvailabilityOverrideRead(
        id=override.id,
        override_date=override.override_date,
        is_unavailable=override.is_unavailable,
        start_time=override.start_time,
        end_time=override.end_time,
        reason=override.reason,
        created_at=override.created_at,
    )


def _link_to_read(link, base_url: str = "") -> BookingLinkRead:
    """Convert BookingLink model to read schema."""
    return BookingLinkRead(
        id=link.id,
        user_id=link.user_id,
        public_slug=link.public_slug,
        is_active=link.is_active,
        full_url=f"{base_url}/book/{link.public_slug}" if base_url else None,
        created_at=link.created_at,
        updated_at=link.updated_at,
    )


def _scheduling(db: Session, appt, session: UserSession, *, can_edit: bool):
    if not settings.SCHEDULING_V2_ENABLED:
        return None
    return appointment_service.scheduling_read(db, appt, can_edit=can_edit)


def _read_appointment(
    db: Session, appt, session: UserSession, *, can_edit: bool
) -> AppointmentRead:
    return appointment_service.to_appointment_read(
        appt,
        appointment_service.get_appointment_context(db, [appt]),
        scheduling=_scheduling(db, appt, session, can_edit=can_edit),
    )


# =============================================================================
# Appointment Types
# =============================================================================


@router.get("/types", response_model=list[AppointmentTypeStaffRead])
def list_appointment_types(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    active_only: Annotated[bool, "fastapi_param"] = Query(True),
):
    """List appointment types for the current user."""
    types = appointment_service.list_appointment_types(
        db=db,
        user_id=session.user_id,
        org_id=session.org_id,
        active_only=active_only,
    )
    return [_type_to_read(t) for t in types]


@router.post(
    "/types",
    response_model=AppointmentTypeStaffRead,
    status_code=201,
    dependencies=[Depends(require_csrf_header)],
)
def create_appointment_type(
    data: AppointmentTypeCreate,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Create a new appointment type."""
    meeting_mode = data.meeting_mode
    if settings.SCHEDULING_V2_ENABLED:
        if "meeting_mode" not in data.model_fields_set:
            meeting_mode = "phone"
        if meeting_mode == "zoom" or "zoom" in (data.meeting_modes or []):
            raise HTTPException(status_code=400, detail="Zoom scheduling is unavailable")
    try:
        appt_type = appointment_service.create_appointment_type(
            db=db,
            org_id=session.org_id,
            user_id=session.user_id,
            name=data.name,
            description=data.description,
            duration_minutes=data.duration_minutes,
            buffer_before_minutes=data.buffer_before_minutes,
            buffer_after_minutes=data.buffer_after_minutes,
            meeting_mode=meeting_mode,
            meeting_modes=data.meeting_modes,
            meeting_location=data.meeting_location,
            dial_in_number=data.dial_in_number,
            auto_approve=data.auto_approve,
            reminder_hours_before=data.reminder_hours_before,
            client_messages=data.client_messages,
        )
        return _type_to_read(appt_type)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch(
    "/types/{type_id}",
    response_model=AppointmentTypeStaffRead,
    dependencies=[Depends(require_csrf_header)],
)
def update_appointment_type(
    type_id: UUID,
    data: AppointmentTypeUpdate,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Update an appointment type."""
    appt_type = appointment_service.get_appointment_type(db, type_id, session.org_id)
    if not appt_type:
        raise HTTPException(status_code=404, detail="Appointment type not found")

    # Verify ownership
    if appt_type.user_id != session.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    if settings.SCHEDULING_V2_ENABLED and (
        data.meeting_mode == "zoom" or "zoom" in (data.meeting_modes or [])
    ):
        raise HTTPException(status_code=400, detail="Zoom scheduling is unavailable")

    try:
        appt_type = appointment_service.update_appointment_type(
            db=db,
            appt_type=appt_type,
            **data.model_dump(exclude_unset=True),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _type_to_read(appt_type)


@router.delete(
    "/types/{type_id}",
    status_code=204,
    dependencies=[Depends(require_csrf_header)],
)
def deactivate_appointment_type(
    type_id: UUID,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
) -> Response:
    """Deactivate an appointment type (soft delete)."""
    appt_type = appointment_service.get_appointment_type(db, type_id, session.org_id)
    if not appt_type:
        raise HTTPException(status_code=404, detail="Appointment type not found")

    if appt_type.user_id != session.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    appointment_service.update_appointment_type(db, appt_type, is_active=False)
    return None


# =============================================================================
# Availability Rules
# =============================================================================


@router.get("/availability", response_model=list[AvailabilityRuleRead])
def get_availability_rules(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Get availability rules for the current user."""
    rules = appointment_service.get_availability_rules(
        db=db,
        user_id=session.user_id,
        org_id=session.org_id,
    )
    return [_rule_to_read(r) for r in rules]


@router.put(
    "/availability",
    response_model=list[AvailabilityRuleRead],
    dependencies=[Depends(require_csrf_header)],
)
def set_availability_rules(
    data: AvailabilityRulesSet,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Replace all availability rules for the current user."""
    try:
        rules = appointment_service.set_availability_rules(
            db=db,
            user_id=session.user_id,
            org_id=session.org_id,
            rules=[r.model_dump() for r in data.rules],
            timezone_name=data.timezone,
        )
        return [_rule_to_read(r) for r in rules]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# =============================================================================
# Availability Overrides
# =============================================================================


@router.get("/overrides", response_model=list[AvailabilityOverrideRead])
def get_availability_overrides(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    date_start: date | None = None,
    date_end: date | None = None,
):
    """Get availability overrides for the current user."""
    overrides = appointment_service.get_availability_overrides(
        db=db,
        user_id=session.user_id,
        org_id=session.org_id,
        date_start=date_start,
        date_end=date_end,
    )
    return [_override_to_read(o) for o in overrides]


@router.post(
    "/overrides",
    response_model=AvailabilityOverrideRead,
    status_code=201,
    dependencies=[Depends(require_csrf_header)],
)
def create_availability_override(
    data: AvailabilityOverrideCreate,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Create or update an availability override."""
    from datetime import time as dt_time

    start_time = dt_time.fromisoformat(data.start_time) if data.start_time else None
    end_time = dt_time.fromisoformat(data.end_time) if data.end_time else None

    try:
        override = appointment_service.set_availability_override(
            db=db,
            user_id=session.user_id,
            org_id=session.org_id,
            override_date=data.override_date,
            is_unavailable=data.is_unavailable,
            start_time=start_time,
            end_time=end_time,
            reason=data.reason,
        )
        return _override_to_read(override)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete(
    "/overrides/{override_id}",
    status_code=204,
    dependencies=[Depends(require_csrf_header)],
)
def delete_availability_override(
    override_id: UUID,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
) -> Response:
    """Delete an availability override."""
    success = appointment_service.delete_availability_override(
        db=db,
        override_id=override_id,
        user_id=session.user_id,
        org_id=session.org_id,
    )
    if not success:
        raise HTTPException(status_code=404, detail="Override not found")
    return None


# =============================================================================
# Booking Link
# =============================================================================


@router.get("/booking-link", response_model=BookingLinkRead)
def get_booking_link(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Get or create booking link for the current user."""
    link = appointment_service.get_or_create_booking_link(
        db=db,
        user_id=session.user_id,
        org_id=session.org_id,
    )
    org = org_service.get_org_by_id(db, session.org_id)
    base_url = org_service.get_org_portal_base_url(org)
    return _link_to_read(link, base_url)


@router.post(
    "/booking-link/regenerate",
    response_model=BookingLinkRead,
    dependencies=[Depends(require_csrf_header)],
)
def regenerate_booking_link(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Return the current booking link (slug rotation disabled)."""
    link = appointment_service.regenerate_booking_link(
        db=db,
        user_id=session.user_id,
        org_id=session.org_id,
    )
    if not link:
        raise HTTPException(status_code=404, detail="Booking link not found")

    org = org_service.get_org_by_id(db, session.org_id)
    base_url = org_service.get_org_portal_base_url(org)
    return _link_to_read(link, base_url)


# =============================================================================
# Booking Preview (Authenticated)
# =============================================================================


@router.get("/booking-preview", response_model=PublicBookingPageRead)
def get_booking_preview(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Preview booking page data for the current user."""
    user = user_service.get_user_by_id(db, session.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Staff not found")

    org = org_service.get_org_by_id(db, session.org_id)
    org_name = org_service.get_org_display_name(org) if org else None
    org_timezone = org.timezone if org else None

    types = appointment_service.list_appointment_types(
        db=db,
        user_id=session.user_id,
        org_id=session.org_id,
        active_only=True,
    )

    return PublicBookingPageRead(
        staff=StaffInfoRead(
            user_id=user.id,
            display_name=user.display_name,
            avatar_url=media_service.get_signed_media_url(user.avatar_url),
        ),
        appointment_types=[_type_to_read(t) for t in types],
        org_name=org_name,
        org_timezone=org_timezone,
    )


@router.get("/booking-preview/slots", response_model=AvailableSlotsResponse)
def get_booking_preview_slots(
    appointment_type_id: UUID,
    date_start: Annotated[date, "fastapi_param"] = Query(description="Start date (YYYY-MM-DD)"),
    date_end: Annotated[date, "fastapi_param"] = Query(
        None, description="End date (defaults to start + 7 days)"
    ),
    client_timezone: Annotated[str | None, "fastapi_param"] = Query(None),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Preview available slots for the current user's booking page."""
    appt_type = appointment_service.get_appointment_type(db, appointment_type_id, session.org_id)
    if not appt_type or not appt_type.is_active:
        raise HTTPException(status_code=404, detail="Appointment type not found")
    if appt_type.user_id != session.user_id:
        raise HTTPException(status_code=400, detail="Appointment type mismatch")

    if not date_end:
        date_end = date_start + timedelta(days=7)

    if (date_end - date_start).days > 30:
        date_end = date_start + timedelta(days=30)

    if not client_timezone:
        org = org_service.get_org_by_id(db, session.org_id)
        client_timezone = org.timezone if org else "America/Los_Angeles"

    try:
        appointment_service.validate_timezone_name(client_timezone, "client timezone")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    query = appointment_service.SlotQuery(
        user_id=session.user_id,
        org_id=session.org_id,
        appointment_type_id=appointment_type_id,
        date_start=date_start,
        date_end=date_end,
        client_timezone=client_timezone,
    )

    try:
        slots = appointment_service.get_available_slots(db, query)
    except CalendarAvailabilityUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return AvailableSlotsResponse(
        slots=[TimeSlotRead(start=s.start, end=s.end) for s in slots],
        appointment_type=_type_to_read(appt_type),
    )


# =============================================================================
# Appointments
# =============================================================================


def _appointment_links(appt):
    return {
        field: getattr(appt, field)
        for field in ("surrogate_id", "intended_parent_id", "donor_id", "match_id", "attempt_id")
    }


@router.post(
    "", response_model=AppointmentRead, status_code=201, dependencies=[Depends(require_csrf_header)]
)
def create_staff_appointment(
    data: StaffAppointmentCreate,
    session: Annotated[UserSession, Depends(get_current_session)],
    db: Annotated[Session, Depends(get_db)],
) -> AppointmentRead:
    links = {
        field: getattr(data, field)
        for field in ("surrogate_id", "intended_parent_id", "donor_id", "match_id", "attempt_id")
    }
    if not any(links.values()):
        raise HTTPException(status_code=400, detail="Select a record for this appointment")
    appointment_service.validate_record_links(db, session, links, action="edit")
    appt_type = appointment_service.get_appointment_type(
        db, data.appointment_type_id, session.org_id
    )
    if not appt_type or appt_type.user_id != session.user_id or not appt_type.is_active:
        raise HTTPException(status_code=404, detail="Appointment type not found")
    try:
        appt = appointment_service.create_booking(
            db=db,
            org_id=session.org_id,
            user_id=session.user_id,
            **data.model_dump(exclude=set(links)),
            record_links=links,
            actor_user_id=session.user_id,
        )
    except scheduling_v2_service.SchedulingConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _read_appointment(db, appt, session, can_edit=True)


@router.get("", response_model=AppointmentListResponse)
def list_appointments(
    request: Request,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    page: Annotated[int, "fastapi_param"] = Query(1, ge=1),
    per_page: Annotated[int, "fastapi_param"] = Query(DEFAULT_PER_PAGE, ge=1, le=MAX_PER_PAGE),
    status: str | None = None,
    date_start: date | None = None,
    date_end: date | None = None,
    surrogate_id: UUID | None = None,
    intended_parent_id: UUID | None = None,
    donor_id: UUID | None = None,
    match_id: UUID | None = None,
    attempt_id: UUID | None = None,
    include_record_history: bool = False,
    q: Annotated[str | None, "fastapi_param"] = Query(
        None, max_length=200, description="Search client name or email"
    ),
    appointment_type_id: UUID | None = None,
    meeting_mode: MeetingMode | None = None,
):
    """List appointments for the current user.

    Optionally filter by surrogate_id and/or intended_parent_id for match-scoped views.
    When both are provided, returns appointments matching EITHER.
    """
    if include_record_history and not match_id:
        raise HTTPException(status_code=400, detail="Record history requires match_id")
    appointment_service.validate_record_links(
        db,
        session,
        {
            "surrogate_id": surrogate_id,
            "intended_parent_id": intended_parent_id,
            "donor_id": donor_id,
            "match_id": match_id,
            "attempt_id": attempt_id,
        },
    )
    offset = (page - 1) * per_page
    appointments, total = appointment_service.list_appointments(
        db=db,
        user_id=session.user_id,
        org_id=session.org_id,
        status=status,
        date_start=date_start,
        date_end=date_end,
        surrogate_id=surrogate_id,
        intended_parent_id=intended_parent_id,
        donor_id=donor_id,
        match_id=match_id,
        attempt_id=attempt_id,
        include_record_history=include_record_history,
        q=q,
        appointment_type_id=appointment_type_id,
        meeting_mode=meeting_mode.value if meeting_mode else None,
        limit=per_page,
        offset=offset,
        session=session,
    )

    pages = (total + per_page - 1) // per_page if per_page > 0 else 0

    context = appointment_service.get_appointment_context(db, appointments)
    # Serialize before the audit commit, which expires each appointment.
    items = [
        appointment_service.to_appointment_list_item(
            a,
            context,
            scheduling=_scheduling(
                db,
                a,
                session,
                can_edit=a.user_id == session.user_id or session.role in ["admin", "developer"],
            ),
        )
        for a in appointments
    ]
    audit_service.log_phi_access(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        target_type="appointment_list",
        target_id=None,
        request=request,
        details={
            "status": status,
            "count": len(appointments),
            "surrogate_id": str(surrogate_id) if surrogate_id else None,
            "intended_parent_id": str(intended_parent_id) if intended_parent_id else None,
            "appointment_type_id": str(appointment_type_id) if appointment_type_id else None,
            "meeting_mode": meeting_mode.value if meeting_mode else None,
            # The search text can hold a client name, so only its presence is logged.
            "searched": bool(q and q.strip()),
        },
    )
    db.commit()
    return AppointmentListResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
        pages=pages,
    )


# Declared before /{appointment_id} so the literal path is not parsed as an id.
@router.get("/status-counts", response_model=AppointmentStatusCounts)
def get_appointment_status_counts(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    date_start: date | None = None,
    date_end: date | None = None,
    q: Annotated[str | None, "fastapi_param"] = Query(
        None, max_length=200, description="Search client name or email"
    ),
    appointment_type_id: UUID | None = None,
    meeting_mode: MeetingMode | None = None,
) -> AppointmentStatusCounts:
    """Count the current user's appointments per status with the list filters."""
    counts = appointment_service.count_appointments_by_status(
        db,
        user_id=session.user_id,
        org_id=session.org_id,
        date_start=date_start,
        date_end=date_end,
        q=q,
        appointment_type_id=appointment_type_id,
        meeting_mode=meeting_mode.value if meeting_mode else None,
        session=session,
    )
    return AppointmentStatusCounts(**counts)


@router.get("/{appointment_id}", response_model=AppointmentRead)
def get_appointment(
    appointment_id: UUID,
    request: Request,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Get appointment details."""
    appt = appointment_service.get_appointment(db, appointment_id, session.org_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    # Verify ownership or admin
    if appt.user_id != session.user_id and session.role not in ["admin", "developer"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    appointment_service.validate_existing_appointment_access(db, session, appt)
    context = appointment_service.get_appointment_context(db, [appt])
    audit_service.log_phi_access(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        target_type="appointment",
        target_id=appt.id,
        request=request,
        details={"surrogate_id": str(appt.surrogate_id) if appt.surrogate_id else None},
    )
    db.commit()
    return appointment_service.to_appointment_read(
        appt,
        context,
        scheduling=_scheduling(db, appt, session, can_edit=True),
    )


@router.patch(
    "/{appointment_id}/link",
    response_model=AppointmentRead,
    dependencies=[Depends(require_csrf_header)],
)
def update_appointment_link(
    appointment_id: UUID,
    data: AppointmentLinkUpdate,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Update explicit record and case associations."""
    appt = appointment_service.get_appointment(db, appointment_id, session.org_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appt.user_id != session.user_id and session.role not in ["admin", "developer"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    links = _appointment_links(appt)
    appointment_service.validate_record_links(db, session, links, action="edit")
    links.update(data.model_dump(exclude_unset=True, exclude={"expected_revision", "request_id"}))
    appointment_service.validate_record_links(db, session, links, action="edit")
    try:
        appointment_service.update_record_links(
            db,
            appt,
            links,
            session.user_id,
            expected_revision=data.expected_revision,
            request_id=data.request_id,
        )
    except scheduling_v2_service.SchedulingConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _read_appointment(db, appt, session, can_edit=True)


@router.post(
    "/{appointment_id}/approve",
    response_model=AppointmentRead,
    dependencies=[Depends(require_csrf_header)],
)
def approve_appointment(
    appointment_id: UUID,
    data: AppointmentMutation | None = None,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Approve a pending appointment."""
    appt = appointment_service.get_appointment(db, appointment_id, session.org_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    if appt.user_id != session.user_id and session.role not in ["admin", "developer"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    appointment_service.validate_existing_appointment_access(db, session, appt, action="edit")

    try:
        appt = appointment_service.approve_booking(
            db=db,
            appointment=appt,
            approved_by_user_id=session.user_id,
            expected_revision=data.expected_revision if data else None,
            request_id=data.request_id if data else None,
        )

        if not settings.SCHEDULING_V2_ENABLED:
            org = org_service.get_org_by_id(db, appt.organization_id)
            base_url = org_service.get_org_portal_base_url(org)
            appointment_email_service.send_confirmed(db, appt, base_url)

        return _read_appointment(db, appt, session, can_edit=True)
    except scheduling_v2_service.SchedulingConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as e:
        raise HTTPException(
            status_code=503 if isinstance(e, CalendarAvailabilityUnavailable) else 400,
            detail=str(e),
        ) from e


@router.get("/{appointment_id}/reschedule/slots", response_model=AvailableSlotsResponse)
def get_reschedule_slots(
    appointment_id: UUID,
    date_start: Annotated[date, "fastapi_param"] = Query(description="Start date (YYYY-MM-DD)"),
    date_end: Annotated[date, "fastapi_param"] = Query(
        None, description="End date (defaults to start date)"
    ),
    client_timezone: Annotated[str | None, "fastapi_param"] = Query(None),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Get available slots for rescheduling an appointment (staff action)."""
    appt = appointment_service.get_appointment(db, appointment_id, session.org_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    if appt.user_id != session.user_id and session.role not in ["admin", "developer"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    appointment_service.validate_existing_appointment_access(db, session, appt, action="edit")

    try:
        slots, appt_type = appointment_service.get_reschedule_slots_for_appointment(
            db=db,
            appointment=appt,
            date_start=date_start,
            date_end=date_end,
            client_timezone=client_timezone,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=503 if isinstance(e, CalendarAvailabilityUnavailable) else 400,
            detail=str(e),
        ) from e

    return AvailableSlotsResponse(
        slots=[TimeSlotRead(start=s.start, end=s.end) for s in slots],
        appointment_type=_type_to_read(appt_type) if appt_type else None,
    )


@router.post(
    "/{appointment_id}/reschedule",
    response_model=AppointmentRead,
    dependencies=[Depends(require_csrf_header)],
)
def reschedule_appointment(
    appointment_id: UUID,
    data: AppointmentReschedule,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Reschedule an appointment (staff action)."""
    appt = appointment_service.get_appointment(db, appointment_id, session.org_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    if appt.user_id != session.user_id and session.role not in ["admin", "developer"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    appointment_service.validate_existing_appointment_access(db, session, appt, action="edit")

    try:
        old_start = appt.scheduled_start  # Save for email
        appt = appointment_service.reschedule_booking(
            db=db,
            appointment=appt,
            new_start=data.scheduled_start,
            by_client=False,
            actor_user_id=session.user_id,
            expected_revision=data.expected_revision,
            request_id=data.request_id,
            override_availability=data.override_availability,
            override_reason=data.override_reason,
        )

        if not settings.SCHEDULING_V2_ENABLED:
            org = org_service.get_org_by_id(db, appt.organization_id)
            base_url = org_service.get_org_portal_base_url(org)
            appointment_email_service.send_rescheduled(db, appt, old_start, base_url)

        return _read_appointment(db, appt, session, can_edit=True)
    except scheduling_v2_service.SchedulingConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/{appointment_id}/cancel",
    response_model=AppointmentRead,
    dependencies=[Depends(require_csrf_header)],
)
def cancel_appointment(
    appointment_id: UUID,
    data: AppointmentCancel,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Cancel an appointment (staff action)."""
    appt = appointment_service.get_appointment(db, appointment_id, session.org_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    if appt.user_id != session.user_id and session.role not in ["admin", "developer"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    appointment_service.validate_existing_appointment_access(db, session, appt, action="edit")

    try:
        appt = appointment_service.cancel_booking(
            db=db,
            appointment=appt,
            reason=data.reason,
            by_client=False,
            actor_user_id=session.user_id,
            expected_revision=data.expected_revision,
            request_id=data.request_id,
        )

        if not settings.SCHEDULING_V2_ENABLED:
            org = org_service.get_org_by_id(db, appt.organization_id)
            base_url = org_service.get_org_portal_base_url(org)
            appointment_email_service.send_cancelled(db, appt, base_url)

        return _read_appointment(db, appt, session, can_edit=True)
    except scheduling_v2_service.SchedulingConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


def _editable_appointment(db: Session, session: UserSession, appointment_id: UUID):
    appointment = appointment_service.get_appointment(db, appointment_id, session.org_id)
    if appointment is None:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if appointment.user_id != session.user_id and session.role not in ["admin", "developer"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    appointment_service.validate_existing_appointment_access(
        db, session, appointment, action="edit"
    )
    return appointment


@router.post(
    "/{appointment_id}/complete",
    response_model=AppointmentRead,
    dependencies=[Depends(require_csrf_header)],
)
def complete_appointment(
    appointment_id: UUID,
    data: AppointmentComplete,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    if not settings.SCHEDULING_V2_ENABLED:
        raise HTTPException(status_code=404, detail="Scheduling action unavailable")
    appointment = _editable_appointment(db, session, appointment_id)
    try:
        appointment = scheduling_v2_service.complete_booking(
            db,
            appointment,
            status=data.status,
            actor_user_id=session.user_id,
            expected_revision=data.expected_revision,
            request_id=data.request_id,
        )
    except scheduling_v2_service.SchedulingConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _read_appointment(db, appointment, session, can_edit=True)


@router.post(
    "/{appointment_id}/sync/retry",
    response_model=AppointmentRead,
    dependencies=[Depends(require_csrf_header)],
)
def retry_appointment_google_sync(
    appointment_id: UUID,
    data: AppointmentMutation,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    if not settings.SCHEDULING_V2_ENABLED:
        raise HTTPException(status_code=404, detail="Scheduling action unavailable")
    appointment = _editable_appointment(db, session, appointment_id)
    actor_scope = scheduling_v2_service.staff_actor_scope(session.user_id)
    request_hash = scheduling_v2_service._request_hash(
        "google_retry",
        {"appointment_id": appointment_id, "expected_revision": data.expected_revision},
    )
    try:
        replay = scheduling_v2_service._replay(
            db,
            org_id=session.org_id,
            actor_scope=actor_scope,
            request_id=data.request_id,
            request_hash=request_hash,
        )
    except scheduling_v2_service.SchedulingConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if replay:
        return _read_appointment(db, replay, session, can_edit=True)
    if data.expected_revision is not None and data.expected_revision != appointment.revision:
        raise HTTPException(status_code=409, detail="Appointment changed; refresh and try again")
    from app.services import appointment_google_sync_service

    try:
        appointment_google_sync_service.retry(db, appointment, commit=False)
        scheduling_v2_service._save_receipt(
            db,
            appointment=appointment,
            actor_scope=actor_scope,
            request_id=data.request_id,
            request_hash=request_hash,
        )
        db.commit()
    except appointment_google_sync_service.GoogleLinkError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.refresh(appointment)
    return _read_appointment(db, appointment, session, can_edit=True)


@router.post(
    "/{appointment_id}/sync/resolve",
    response_model=AppointmentRead,
    dependencies=[Depends(require_csrf_header)],
)
def resolve_appointment_google_conflict(
    appointment_id: UUID,
    data: AppointmentSyncResolve,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    if not settings.SCHEDULING_V2_ENABLED:
        raise HTTPException(status_code=404, detail="Scheduling action unavailable")
    appointment = _editable_appointment(db, session, appointment_id)
    if data.expected_revision is None:
        raise HTTPException(status_code=400, detail="Expected revision is required")
    actor_scope = scheduling_v2_service.staff_actor_scope(session.user_id)
    request_hash = scheduling_v2_service._request_hash(
        "google_resolve",
        {
            "appointment_id": appointment_id,
            "expected_revision": data.expected_revision,
            "expected_etag": data.expected_etag,
            "resolution": data.resolution,
        },
    )
    try:
        replay = scheduling_v2_service._replay(
            db,
            org_id=session.org_id,
            actor_scope=actor_scope,
            request_id=data.request_id,
            request_hash=request_hash,
        )
    except scheduling_v2_service.SchedulingConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if replay:
        return _read_appointment(db, replay, session, can_edit=True)
    from app.services import appointment_google_sync_service

    try:
        external_trigger = appointment_google_sync_service.resolve_conflict(
            db,
            appointment,
            resolution=data.resolution,
            expected_revision=data.expected_revision,
            expected_etag=data.expected_etag,
            actor_user_id=session.user_id,
            commit=False,
        )
        scheduling_v2_service._save_receipt(
            db,
            appointment=appointment,
            actor_scope=actor_scope,
            request_id=data.request_id,
            request_hash=request_hash,
        )
        db.commit()
    except (appointment_google_sync_service.GoogleLinkError, ValueError) as exc:
        db.rollback()
        try:
            replay = scheduling_v2_service._replay(
                db,
                org_id=session.org_id,
                actor_scope=actor_scope,
                request_id=data.request_id,
                request_hash=request_hash,
            )
        except scheduling_v2_service.SchedulingConflict as replay_exc:
            raise HTTPException(status_code=409, detail=str(replay_exc)) from replay_exc
        if replay:
            return _read_appointment(db, replay, session, can_edit=True)
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    db.refresh(appointment)
    if external_trigger is not None:
        scheduling_v2_service.fire_appointment_workflows(db, appointment, external_trigger)
    return _read_appointment(db, appointment, session, can_edit=True)
