"""Surrogates read-only routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_session, get_db
from app.core.permissions import PermissionKey
from app.core.security import decode_export_token
from app.core.surrogate_access import check_surrogate_access
from app.db.enums import AuditEventType, Role, SurrogateSource
from app.schemas.auth import UserSession
from app.schemas.medical_record import MedicalRecordRead
from app.schemas.surrogate import (
    SurrogateActivityRead,
    SurrogateActivityResponse,
    SurrogateListResponse,
    SurrogateRead,
    SurrogateStats,
    SurrogateStatusHistoryRead,
)
from app.schemas.task import TaskListItem
from app.services import (
    analytics_shared,
    intelligent_suggestions_service,
    medical_record_service,
    org_service,
    permission_policy_service,
    permission_service,
    surrogate_service,
    user_service,
)
from app.utils.pagination import DEFAULT_PER_PAGE, MAX_PER_PAGE

from .surrogates_shared import _surrogate_to_list_item, _surrogate_to_read

router = APIRouter()
export_router = APIRouter()


class SurrogateCaseDetailsExportView(BaseModel):
    surrogate: SurrogateRead
    medical_records: list[MedicalRecordRead]
    activities: list[SurrogateActivityRead]
    tasks: list[TaskListItem]
    show_pregnancy: bool


class IntelligentSuggestionSummaryRead(BaseModel):
    total: int
    counts: dict[str, int]
    has_suggestions: bool


def _require_owner_filter_access(session: UserSession, db: Session, owner_id: UUID | None) -> None:
    if not owner_id or owner_id == session.user_id:
        return
    if permission_policy_service.is_enabled(db, session.org_id):
        return
    if session.role in (Role.ADMIN, Role.DEVELOPER):
        return
    if session.role == Role.CASE_MANAGER:
        return
    raise HTTPException(
        status_code=403,
        detail="Not authorized to view other users' surrogates",
    )


@router.get("/accessible-owners")
def list_accessible_surrogate_owners(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
) -> list[dict[str, object]]:
    """List assignees the current user may use as surrogate owner filters."""
    if session.role in (Role.ADMIN, Role.DEVELOPER, Role.CASE_MANAGER):
        return surrogate_service.list_assignees(db, session.org_id)
    return []


@router.get("/stats", response_model=SurrogateStats)
def get_surrogate_stats(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    from_date: Annotated[str | None, "fastapi_param"] = Query(
        None, description="ISO date or datetime string"
    ),
    to_date: Annotated[str | None, "fastapi_param"] = Query(
        None, description="ISO date or datetime string"
    ),
    timezone_name: Annotated[str | None, "fastapi_param"] = Query(
        None, alias="timezone", description="IANA timezone name"
    ),
    pipeline_id: Annotated[UUID | None, "fastapi_param"] = Query(
        None, description="Filter by pipeline UUID"
    ),
    owner_id: Annotated[UUID | None, "fastapi_param"] = Query(
        None, description="Filter by owner UUID"
    ),
):
    """Get aggregated surrogate statistics for dashboard with period comparisons."""
    _require_owner_filter_access(session, db, owner_id)

    start, end = analytics_shared.parse_date_range(
        from_date,
        to_date,
        inclusive_date_end=True,
        timezone_name=timezone_name,
    )

    stats = surrogate_service.get_surrogate_stats(
        db,
        session.org_id,
        start=start if from_date or to_date else None,
        end=end if from_date or to_date else None,
        pipeline_id=pipeline_id,
        owner_id=owner_id,
        role_filter=session.role,
        user_id=session.user_id,
    )

    return SurrogateStats(
        total=stats["total"],
        by_status=stats["by_status"],
        this_week=stats["this_week"],
        last_week=stats["last_week"],
        week_change_pct=stats["week_change_pct"],
        new_leads_24h=stats["new_leads_24h"],
        new_leads_prev_24h=stats["new_leads_prev_24h"],
        new_leads_change_pct=stats["new_leads_change_pct"],
        pending_tasks=stats["pending_tasks"],
    )


@router.get("/assignees")
def get_assignees(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
) -> object:
    """Get list of org members who can be assigned surrogates."""
    return surrogate_service.list_assignees(db, session.org_id)


@router.get("/unassigned-queue", response_model=SurrogateListResponse)
def list_unassigned_queue(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    page: Annotated[int, "fastapi_param"] = Query(1, ge=1),
    per_page: Annotated[int, "fastapi_param"] = Query(DEFAULT_PER_PAGE, ge=1, le=MAX_PER_PAGE),
):
    """List surrogates in the system Unassigned queue (ready for intake claim)."""
    if session.role not in (Role.ADMIN, Role.DEVELOPER):
        raise HTTPException(status_code=403, detail="Only admins can view the unassigned queue")

    surrogates, total = surrogate_service.list_unassigned_queue(
        db=db,
        org_id=session.org_id,
        page=page,
        per_page=per_page,
    )

    pages = (total + per_page - 1) // per_page if per_page > 0 else 0

    return SurrogateListResponse(
        items=[_surrogate_to_list_item(s) for s in surrogates],
        total=total,
        page=page,
        per_page=per_page,
        pages=pages,
    )


def list_surrogates(
    request: Request,
    session: UserSession = Depends(get_current_session),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    per_page: int = Query(DEFAULT_PER_PAGE, ge=1, le=MAX_PER_PAGE),
    cursor: str | None = Query(None, description="Cursor for keyset pagination"),
    include_total: bool | None = Query(
        None,
        description="Include total count and page count in the response",
    ),
    stage_id: UUID | None = None,
    source: SurrogateSource | None = None,
    is_priority: bool | None = Query(
        None,
        description="When true, only include priority surrogates",
    ),
    owner_id: UUID | None = None,
    q: str | None = Query(None, max_length=100),
    include_archived: bool = False,
    queue_id: UUID | None = None,
    owner_type: str | None = Query(None, pattern="^(user|queue)$"),
    created_from: str | None = Query(None, description="Filter by creation date from (ISO format)"),
    created_to: str | None = Query(None, description="Filter by creation date to (ISO format)"),
    dynamic_filter: str | None = Query(
        None,
        description="Dynamic filter key (intelligent suggestions / dashboard attention)",
    ),
    sort_by: str | None = Query(None, description="Column to sort by"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$", description="Sort direction"),
) -> SurrogateListResponse:
    """List surrogates with filters and pagination."""
    from app.services import audit_service, permission_service

    _require_owner_filter_access(session, db, owner_id)

    exclude_stage_types = []
    if not permission_service.check_permission(
        db,
        session.org_id,
        session.user_id,
        session.role.value,
        "view_post_approval_surrogates",
    ) and not permission_policy_service.is_enabled(db, session.org_id):
        exclude_stage_types.append("post_approval")

    include_total = include_total if include_total is not None else cursor is None

    try:
        surrogates, total, next_cursor = surrogate_service.list_surrogates(
            db=db,
            org_id=session.org_id,
            page=page,
            per_page=per_page,
            cursor=cursor,
            stage_id=stage_id,
            source=source,
            is_priority=is_priority,
            owner_id=owner_id,
            q=q,
            include_archived=include_archived,
            role_filter=session.role,
            user_id=session.user_id,
            owner_type=owner_type,
            queue_id=queue_id,
            created_from=created_from,
            created_to=created_to,
            exclude_stage_types=exclude_stage_types if exclude_stage_types else None,
            dynamic_filter=dynamic_filter,
            sort_by=sort_by,
            sort_order=sort_order,
            include_total=include_total,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    pages = (total + per_page - 1) // per_page if total is not None and per_page > 0 else None

    q_type = None
    if q:
        if "@" in q:
            q_type = "email"
        else:
            digit_count = sum(1 for ch in q if ch.isdigit())
            q_type = "phone" if digit_count >= 7 else "text"

    # Serialize before the audit commit, which expires each surrogate.
    items = [
        _surrogate_to_list_item(s, last_activity_at=getattr(s, "last_activity_at", None))
        for s in surrogates
    ]
    audit_service.log_phi_access(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        target_type="surrogate_list",
        target_id=None,
        request=request,
        details={
            "count": len(surrogates),
            "page": page,
            "per_page": per_page,
            "include_archived": include_archived,
            "stage_id": str(stage_id) if stage_id else None,
            "owner_id": str(owner_id) if owner_id else None,
            "owner_type": owner_type,
            "queue_id": str(queue_id) if queue_id else None,
            "source": source.value if source else None,
            "is_priority": is_priority,
            "q_type": q_type,
            "created_from": created_from,
            "created_to": created_to,
            "dynamic_filter": dynamic_filter,
        },
    )
    db.commit()

    return SurrogateListResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
        pages=pages,
        next_cursor=next_cursor,
    )


@router.get("/created-dates", response_model=list[str])
def list_surrogate_created_dates(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    stage_id: UUID | None = None,
    source: SurrogateSource | None = None,
    is_priority: Annotated[bool | None, "fastapi_param"] = Query(
        None,
        description="When true, only include priority surrogates",
    ),
    owner_id: UUID | None = None,
    q: Annotated[str | None, "fastapi_param"] = Query(None, max_length=100),
    include_archived: bool = False,
    queue_id: UUID | None = None,
    owner_type: Annotated[str | None, "fastapi_param"] = Query(None, pattern="^(user|queue)$"),
    dynamic_filter: Annotated[str | None, "fastapi_param"] = Query(
        None,
        description="Dynamic filter key (intelligent suggestions / dashboard attention)",
    ),
):
    """List distinct surrogate created_at dates for the current filter context."""
    from app.services import permission_service

    _require_owner_filter_access(session, db, owner_id)

    exclude_stage_types = []
    if not permission_service.check_permission(
        db,
        session.org_id,
        session.user_id,
        session.role.value,
        "view_post_approval_surrogates",
    ) and not permission_policy_service.is_enabled(db, session.org_id):
        exclude_stage_types.append("post_approval")

    try:
        return surrogate_service.list_surrogate_created_dates(
            db=db,
            org_id=session.org_id,
            stage_id=stage_id,
            source=source,
            is_priority=is_priority,
            owner_id=owner_id,
            q=q,
            include_archived=include_archived,
            role_filter=session.role,
            user_id=session.user_id,
            owner_type=owner_type,
            queue_id=queue_id,
            exclude_stage_types=exclude_stage_types if exclude_stage_types else None,
            dynamic_filter=dynamic_filter,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/intelligent-suggestions/summary",
    response_model=IntelligentSuggestionSummaryRead,
)
def get_intelligent_suggestions_summary(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    summary = intelligent_suggestions_service.get_intelligent_summary(
        db,
        org_id=session.org_id,
        user_id=session.user_id,
        user_role=session.role.value,
    )
    total = int(summary.get("total", 0))
    counts = summary.get("counts", {})
    return IntelligentSuggestionSummaryRead(
        total=total,
        counts=counts,
        has_suggestions=total > 0,
    )


@router.get("/claim-queue", response_model=SurrogateListResponse)
def list_claim_queue(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    page: Annotated[int, "fastapi_param"] = Query(1, ge=1),
    per_page: Annotated[int, "fastapi_param"] = Query(DEFAULT_PER_PAGE, ge=1, le=MAX_PER_PAGE),
):
    """List approved surrogates in Surrogate Pool (ready for claim)."""
    permission = (
        "assign_surrogates"
        if permission_policy_service.is_enabled(db, session.org_id)
        else "view_post_approval_surrogates"
    )
    if not permission_service.check_permission(
        db, session.org_id, session.user_id, session.role.value, permission
    ):
        raise HTTPException(status_code=403, detail=f"Missing permission: {permission}")
    if session.role not in (Role.CASE_MANAGER, Role.ADMIN, Role.DEVELOPER):
        raise HTTPException(status_code=403, detail="Only case managers can view the claim queue")

    surrogates, total = surrogate_service.list_claim_queue(
        db=db,
        org_id=session.org_id,
        session=session,
        page=page,
        per_page=per_page,
    )

    pages = (total + per_page - 1) // per_page if per_page > 0 else 0

    return SurrogateListResponse(
        items=[_surrogate_to_list_item(s) for s in surrogates],
        total=total,
        page=page,
        per_page=per_page,
        pages=pages,
    )


@router.get("/{surrogate_id:uuid}", response_model=SurrogateRead)
def get_surrogate(
    surrogate_id: UUID,
    request: Request,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Get surrogate by ID (respects permission-based access)."""
    surrogate = surrogate_service.get_surrogate(db, session.org_id, surrogate_id)
    if not surrogate:
        raise HTTPException(status_code=404, detail="Surrogate not found")

    check_surrogate_access(surrogate, session.role, session.user_id, db=db, org_id=session.org_id)

    from app.services import audit_service

    audit_service.log_event(
        db=db,
        org_id=session.org_id,
        event_type=AuditEventType.DATA_VIEW_SURROGATE,
        actor_user_id=session.user_id,
        target_type="surrogate",
        target_id=surrogate.id,
        request=request,
    )
    audit_service.log_phi_access(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        target_type="surrogate",
        target_id=surrogate.id,
        request=request,
        details={"view": "surrogate_detail"},
    )
    db.commit()

    return _surrogate_to_read(surrogate, db)


@router.get("/{surrogate_id:uuid}/export")
def export_surrogate_packet(
    surrogate_id: UUID,
    request: Request,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
) -> object:
    """Export case details and include the latest application when available."""
    from app.services import audit_service, pdf_export_service

    surrogate = surrogate_service.get_surrogate(db, session.org_id, surrogate_id)
    if not surrogate:
        raise HTTPException(status_code=404, detail="Surrogate not found")

    check_surrogate_access(surrogate, session.role, session.user_id, db=db, org_id=session.org_id)

    org = org_service.get_org_by_id(db, session.org_id)
    org_name = org.name if org else ""
    surrogate_name = (
        surrogate.full_name or f"Surrogate #{surrogate.surrogate_number or surrogate.id}"
    )

    try:
        pdf_bytes, includes_application = pdf_export_service.export_surrogate_packet_pdf(
            db=db,
            org_id=session.org_id,
            surrogate_id=surrogate_id,
            surrogate_name=surrogate_name,
            org_name=org_name,
        )
    except pdf_export_service.PdfRendererBusyError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
            headers={"Retry-After": "5"},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    audit_service.log_event(
        db=db,
        org_id=session.org_id,
        event_type=AuditEventType.DATA_VIEW_SURROGATE,
        actor_user_id=session.user_id,
        target_type="surrogate",
        target_id=surrogate.id,
        request=request,
    )
    audit_service.log_phi_access(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        target_type="surrogate",
        target_id=surrogate.id,
        request=request,
        details={
            "view": "surrogate_overview_application_export",
            "includes_application": includes_application,
        },
    )
    db.commit()

    filename = f"surrogate_export_{surrogate.surrogate_number or surrogate_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Includes-Application": str(includes_application).lower(),
        },
    )


@export_router.get(
    "/surrogates/{surrogate_id:uuid}/export-view",
    response_model=SurrogateCaseDetailsExportView,
)
def get_surrogate_export_view(
    surrogate_id: UUID,
    export_token: Annotated[str, "fastapi_param"] = Query(alias="export_token"),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
) -> SurrogateCaseDetailsExportView:
    """Token-authenticated payload for rendering the case details print view."""
    from app.services import pipeline_service, task_service

    try:
        payload = decode_export_token(export_token)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid export token") from exc

    if payload.get("purpose") != "case_details_export":
        raise HTTPException(status_code=401, detail="Invalid export token")
    if payload.get("surrogate_id") != str(surrogate_id):
        raise HTTPException(status_code=403, detail="Export token scope mismatch")

    org_id = payload.get("org_id")
    if not org_id:
        raise HTTPException(status_code=401, detail="Invalid export token")
    try:
        org_uuid = UUID(org_id)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid export token") from exc

    surrogate = surrogate_service.get_surrogate(db, org_uuid, surrogate_id)
    if not surrogate:
        raise HTTPException(status_code=404, detail="Surrogate not found")

    surrogate_read = _surrogate_to_read(surrogate, db)

    from app.services import surrogate_stage_context

    current_stage = surrogate_stage_context.get_stage_context(db, surrogate).effective_stage
    heartbeat_stage = None
    if current_stage:
        heartbeat_stage = pipeline_service.get_stage_by_key(
            db,
            current_stage.pipeline_id,
            "heartbeat_confirmed",
        )

    is_terminal_intake_outcome = bool(
        current_stage
        and (
            pipeline_service.stage_matches_key(current_stage, "lost")
            or pipeline_service.stage_matches_key(current_stage, "disqualified")
        )
    )
    show_pregnancy = bool(
        current_stage
        and heartbeat_stage
        and current_stage.order >= heartbeat_stage.order
        and not is_terminal_intake_outcome
    )

    activity_data, _ = surrogate_service.list_surrogate_activity(
        db=db,
        org_id=org_uuid,
        surrogate_id=surrogate_id,
        page=1,
        per_page=DEFAULT_PER_PAGE,
    )
    activities = [
        SurrogateActivityRead(
            id=item["id"],
            activity_type=item["activity_type"],
            actor_user_id=item["actor_user_id"],
            actor_name=item["actor_name"],
            details=item["details"],
            created_at=item["created_at"],
        )
        for item in activity_data
    ]

    tasks, _ = task_service.list_tasks(
        db=db,
        org_id=org_uuid,
        page=1,
        per_page=DEFAULT_PER_PAGE,
        surrogate_id=surrogate_id,
        exclude_approvals=True,
    )
    task_context = task_service.get_task_context(db, org_uuid, tasks)
    task_items = [task_service.to_task_list_item(task, task_context) for task in tasks]

    medical_records = medical_record_service.list_records(
        db, medical_record_service.RecordOwner.for_surrogate(surrogate)
    ).records
    return SurrogateCaseDetailsExportView(
        surrogate=surrogate_read,
        medical_records=[record for record in medical_records if record.status == "current"],
        activities=activities,
        tasks=task_items,
        show_pregnancy=show_pregnancy,
    )


@router.get("/{surrogate_id:uuid}/history", response_model=list[SurrogateStatusHistoryRead])
def get_surrogate_history(
    surrogate_id: UUID,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Get status change history for a surrogate."""
    surrogate = surrogate_service.get_surrogate(db, session.org_id, surrogate_id)
    if not surrogate:
        raise HTTPException(status_code=404, detail="Surrogate not found")

    check_surrogate_access(surrogate, session.role, session.user_id, db=db, org_id=session.org_id)

    history = surrogate_service.get_status_history(db, surrogate_id, session.org_id)

    user_ids = {
        user_id
        for h in history
        for user_id in (h.changed_by_user_id, h.approved_by_user_id)
        if user_id
    }
    users_by_id = user_service.get_display_names_by_ids(db, user_ids)

    result = []
    for h in history:
        changed_by_name = users_by_id.get(h.changed_by_user_id)

        result.append(
            SurrogateStatusHistoryRead(
                id=h.id,
                from_stage_id=h.from_stage_id,
                to_stage_id=h.to_stage_id,
                from_label_snapshot=h.from_label_snapshot,
                to_label_snapshot=h.to_label_snapshot,
                changed_by_user_id=h.changed_by_user_id,
                changed_by_name=changed_by_name,
                reason=h.reason,
                changed_at=h.changed_at,
                effective_at=h.effective_at,
                recorded_at=h.recorded_at,
                requested_at=h.requested_at,
                approved_by_user_id=h.approved_by_user_id,
                approved_by_name=users_by_id.get(h.approved_by_user_id),
                approved_at=h.approved_at,
                is_undo=h.is_undo,
                request_id=h.request_id,
            )
        )

    return result


@router.get("/{surrogate_id:uuid}/activity", response_model=SurrogateActivityResponse)
def get_surrogate_activity(
    surrogate_id: UUID,
    page: Annotated[int, "fastapi_param"] = Query(1, ge=1),
    per_page: Annotated[int, "fastapi_param"] = Query(DEFAULT_PER_PAGE, ge=1, le=MAX_PER_PAGE),
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Get comprehensive activity log for a surrogate (paginated)."""
    surrogate = surrogate_service.get_surrogate(db, session.org_id, surrogate_id)
    if not surrogate:
        raise HTTPException(status_code=404, detail="Surrogate not found")

    check_surrogate_access(surrogate, session.role, session.user_id, db=db, org_id=session.org_id)

    items_data, total = surrogate_service.list_surrogate_activity(
        db=db,
        org_id=session.org_id,
        surrogate_id=surrogate_id,
        page=page,
        per_page=per_page,
        include_note_previews=permission_service.check_permission(
            db,
            session.org_id,
            session.user_id,
            session.role.value,
            PermissionKey.SURROGATES_VIEW_NOTES.value,
        ),
    )
    pages = (total + per_page - 1) // per_page if total > 0 else 1

    items = [
        SurrogateActivityRead(
            id=item["id"],
            activity_type=item["activity_type"],
            actor_user_id=item["actor_user_id"],
            actor_name=item["actor_name"],
            details=item["details"],
            created_at=item["created_at"],
        )
        for item in items_data
    ]

    return SurrogateActivityResponse(
        items=items,
        total=total,
        page=page,
        pages=pages,
    )
