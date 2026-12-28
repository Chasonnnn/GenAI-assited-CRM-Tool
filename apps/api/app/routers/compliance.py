"""Compliance router - retention policies and legal holds."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_db, require_csrf_header, require_permission
from app.core.permissions import PermissionKey as P
from app.db.enums import JobType
from app.schemas.auth import UserSession
from app.schemas.compliance import (
    LegalHoldCreate,
    LegalHoldListResponse,
    LegalHoldRead,
    PurgeExecuteResponse,
    PurgePreviewItem,
    PurgePreviewResponse,
    PurgeStatusResponse,
    RetentionPolicyRead,
    RetentionPolicyUpsert,
)
from app.services import audit_service, compliance_service, job_service
from app.utils.pagination import PaginationParams, get_pagination

router = APIRouter(prefix="/compliance", tags=["Compliance"])


@router.get("/policies", response_model=list[RetentionPolicyRead])
def list_policies(
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(P.COMPLIANCE_MANAGE)
    ),
) -> list[RetentionPolicyRead]:
    """List retention policies for the organization."""
    return compliance_service.list_retention_policies(db, session.org_id)


@router.post(
    "/policies",
    response_model=RetentionPolicyRead,
    dependencies=[Depends(require_csrf_header)],
)
def upsert_policy(
    payload: RetentionPolicyUpsert,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(P.COMPLIANCE_MANAGE)
    ),
) -> RetentionPolicyRead:
    """Create or update a retention policy."""
    try:
        return compliance_service.upsert_retention_policy(
            db=db,
            org_id=session.org_id,
            user_id=session.user_id,
            entity_type=payload.entity_type,
            retention_days=payload.retention_days,
            is_active=payload.is_active,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/legal-holds", response_model=LegalHoldListResponse)
def list_legal_holds(
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(P.COMPLIANCE_MANAGE)
    ),
    pagination: Annotated[PaginationParams, "fastapi_param"] = Depends(get_pagination),
) -> LegalHoldListResponse:
    """List legal holds for the organization."""
    items, total = compliance_service.list_legal_holds(db, session.org_id, pagination)
    pages = (
        (total + pagination.per_page - 1) // pagination.per_page if pagination.per_page > 0 else 0
    )
    return LegalHoldListResponse(
        items=items,
        total=total,
        page=pagination.page,
        per_page=pagination.per_page,
        pages=pages,
    )


@router.post(
    "/legal-holds",
    response_model=LegalHoldRead,
    dependencies=[Depends(require_csrf_header)],
)
def create_legal_hold(
    payload: LegalHoldCreate,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(P.COMPLIANCE_MANAGE)
    ),
) -> LegalHoldRead:
    """Create a legal hold (org-wide or entity-specific)."""
    return compliance_service.create_legal_hold(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        reason=payload.reason,
    )


@router.post(
    "/legal-holds/{hold_id}/release",
    response_model=LegalHoldRead,
    dependencies=[Depends(require_csrf_header)],
)
def release_legal_hold(
    hold_id: UUID,
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(P.COMPLIANCE_MANAGE)
    ),
) -> LegalHoldRead:
    """Release a legal hold."""
    hold = compliance_service.release_legal_hold(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        hold_id=hold_id,
    )
    if not hold:
        raise HTTPException(status_code=404, detail="Legal hold not found or already released")
    return hold


@router.get(
    "/purge-status",
    response_model=PurgeStatusResponse,
    dependencies=[Depends(require_permission(P.COMPLIANCE_MANAGE))],
)
def purge_status() -> PurgeStatusResponse:
    """Tell whether this deployment allows retention purges."""
    return PurgeStatusResponse(enabled=settings.DATA_PURGE_ENABLED)


@router.get("/purge-preview", response_model=PurgePreviewResponse)
def purge_preview(
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(P.COMPLIANCE_PURGE)
    ),
) -> PurgePreviewResponse:
    """Preview data purge counts by entity type."""
    results = compliance_service.preview_purge(db, session.org_id)
    audit_service.log_compliance_purge_previewed(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        results=[{"entity_type": item.entity_type, "count": item.count} for item in results],
    )
    db.commit()
    return PurgePreviewResponse(
        items=[PurgePreviewItem(entity_type=item.entity_type, count=item.count) for item in results]
    )


@router.post(
    "/purge-execute",
    response_model=PurgeExecuteResponse,
    dependencies=[Depends(require_csrf_header)],
)
def purge_execute(
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(P.COMPLIANCE_PURGE)
    ),
) -> PurgeExecuteResponse:
    """Execute data purge based on retention policies."""
    try:
        compliance_service.ensure_data_purge_enabled()
    except compliance_service.DataPurgeDisabledError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    job = job_service.schedule_job(
        db=db,
        org_id=session.org_id,
        job_type=JobType.DATA_PURGE,
        payload={"org_id": str(session.org_id), "user_id": str(session.user_id)},
    )
    return PurgeExecuteResponse(job_id=job.id)
