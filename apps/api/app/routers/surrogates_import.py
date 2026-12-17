"""
CSV Import API endpoints.

Provides REST interface for bulk surrogate imports via CSV upload.
"""

import asyncio
import os
from collections.abc import AsyncIterator
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import (
    get_current_session,
    get_db,
    require_csrf_header,
    require_permission,
)
from app.core.permissions import PermissionKey as P
from app.core.policies import POLICIES
from app.core.record_creation import require_record_creation
from app.core.safe_errors import provider_error_message, safe_error_text
from app.db.enums import SurrogateSource
from app.schemas.auth import UserSession
from app.schemas.import_template import (
    ColumnMappingItem,
    ColumnSuggestionResponse,
    EnhancedImportPreviewResponse,
    ImportApprovalItem,
    ImportRejectRequest,
    MatchingTemplate,
)
from app.services import import_service
from app.utils.sse import STREAM_HEADERS, format_sse, sse_preamble

router = APIRouter(
    prefix="/surrogates/import",
    tags=["surrogates", "import"],
    dependencies=[Depends(require_permission(POLICIES["surrogates"].actions["import"]))],
)


def _sanitize_deduplication_stats(stats: dict | None) -> dict | None:
    if not stats:
        return None
    return {
        "total": stats.get("total"),
        "new_records": stats.get("new_records"),
        "duplicate_emails_db": stats.get("duplicate_emails_db"),
        "duplicate_emails_csv": stats.get("duplicate_emails_csv"),
    }


# =============================================================================
# Schemas
# =============================================================================


class ImportHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    status: str
    total_rows: int
    imported_count: int | None
    skipped_count: int | None
    error_count: int | None
    deduplication_stats: dict | None = None
    created_at: str
    completed_at: str | None


class ImportDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    filename: str
    status: str
    total_rows: int
    imported_count: int | None
    skipped_count: int | None
    error_count: int | None
    errors: list[dict] | None
    deduplication_stats: dict | None = None
    created_at: str
    completed_at: str | None


class ImportSubmitResponse(BaseModel):
    import_id: UUID
    status: str
    deduplication_stats: dict | None = None
    message: str | None = None
    total_rows: int | None = None
    new_count: int | None = None
    duplicate_count: int | None = None


class ImportApprovalResponse(BaseModel):
    import_id: UUID
    status: str
    rejection_reason: str | None = None
    message: str | None = None


class ImportActionResponse(BaseModel):
    import_id: UUID
    status: str
    message: str | None = None
    job_id: UUID | None = None


# =============================================================================
# Endpoints
# =============================================================================


@router.get("", response_model=list[ImportHistoryItem])
def list_imports(
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """List recent imports for the organization."""
    imports = import_service.list_imports(
        db=db,
        org_id=session.org_id,
        limit=50,
    )

    return [
        ImportHistoryItem(
            id=imp.id,
            filename=imp.filename,
            status=imp.status,
            total_rows=imp.total_rows,
            imported_count=imp.imported_count,
            skipped_count=imp.skipped_count,
            error_count=imp.error_count,
            deduplication_stats=_sanitize_deduplication_stats(imp.deduplication_stats),
            created_at=imp.created_at.isoformat(),
            completed_at=imp.completed_at.isoformat() if imp.completed_at else None,
        )
        for imp in imports
    ]


# NOTE: /pending MUST come before /{import_id} to avoid routing conflict
@router.get("/pending", response_model=list[ImportApprovalItem])
def list_pending_approvals(
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(POLICIES["org_settings"].default)
    ),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """List imports awaiting approval."""
    imports = import_service.list_pending_approvals(db, session.org_id)

    response_items: list[ImportApprovalItem] = []
    for imp in imports:
        dedup_stats = imp.deduplication_stats
        if dedup_stats:
            duplicates = dedup_stats.get("duplicates") or []
            duplicate_count = dedup_stats.get("duplicate_emails_db", len(duplicates)) or len(
                duplicates
            )
            new_records = dedup_stats.get("new_records")
            if new_records is None:
                new_records = max(imp.total_rows - int(duplicate_count), 0)
            dedup_stats = {
                **dedup_stats,
                "duplicates": duplicates,
                "new_records": new_records,
            }

        response_items.append(
            ImportApprovalItem(
                id=imp.id,
                filename=imp.filename,
                status=imp.status,
                total_rows=imp.total_rows,
                created_at=imp.created_at,
                created_by_name=imp.created_by.display_name if imp.created_by else None,
                deduplication_stats=dedup_stats,
                column_mapping_snapshot=imp.column_mapping_snapshot,
                backdate_created_at=imp.backdate_created_at,
            )
        )

    return response_items


@router.get("/{import_id:uuid}", response_model=ImportDetailResponse)
def get_import_details(
    import_id: UUID,
    request: Request,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Get detailed import information including errors."""
    import_record = import_service.get_import(
        db=db,
        org_id=session.org_id,
        import_id=import_id,
    )

    if not import_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import not found")

    from app.services import audit_service

    audit_service.log_phi_access(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        target_type="surrogate_import_detail",
        target_id=import_record.id,
        request=request,
        details={
            "status": import_record.status,
            "total_rows": import_record.total_rows,
            "imported_count": import_record.imported_count,
            "skipped_count": import_record.skipped_count,
            "error_count": import_record.error_count,
        },
    )
    db.commit()

    return ImportDetailResponse(
        id=import_record.id,
        filename=import_record.filename,
        status=import_record.status,
        total_rows=import_record.total_rows,
        imported_count=import_record.imported_count,
        skipped_count=import_record.skipped_count,
        error_count=import_record.error_count,
        errors=import_record.errors,
        deduplication_stats=_sanitize_deduplication_stats(import_record.deduplication_stats),
        created_at=import_record.created_at.isoformat(),
        completed_at=import_record.completed_at.isoformat() if import_record.completed_at else None,
    )


# =============================================================================
# Enhanced Preview (v2)
# =============================================================================


@router.post(
    "/preview/enhanced",
    response_model=EnhancedImportPreviewResponse,
    dependencies=[Depends(require_csrf_header)],
)
async def preview_csv_enhanced(
    request: Request,
    file: Annotated[UploadFile, "fastapi_param"] = File(description="CSV file to preview"),
    apply_template: bool = True,
    enable_ai: bool = False,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """
    Enhanced CSV preview with smart detection and column suggestions.

    Features:
    - Auto-detects encoding (UTF-8, UTF-16, etc.)
    - Auto-detects delimiter (comma, tab, etc.)
    - Provides column mapping suggestions with confidence scores
    - Shows matching templates
    - Indicates AI availability for unmatched columns
    """
    filename = file.filename or ""
    lower_filename = filename.lower()
    if not filename or not (lower_filename.endswith(".csv") or lower_filename.endswith(".tsv")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a CSV or TSV file",
        )
    normalized_content_type = (file.content_type or "").split(";", 1)[0].strip().lower()
    expected_mime_types = (
        {
            "text/csv",
            "application/csv",
            "application/vnd.ms-excel",
            "text/plain",
        }
        if lower_filename.endswith(".csv")
        else {
            "text/tab-separated-values",
            "text/tsv",
            "application/tab-separated-values",
            "text/plain",
        }
    )
    if normalized_content_type and normalized_content_type not in expected_mime_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content type does not match file extension",
        )

    # Enforce size limit BEFORE reading into memory.
    try:
        file.file.seek(0, os.SEEK_END)
        file_size = file.file.tell()
        file.file.seek(0)
    except Exception:
        file_size = None
        try:
            file.file.seek(0)
        except Exception:
            pass

    max_bytes = settings.IMPORT_CSV_MAX_BYTES
    if file_size is not None and file_size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="File too large",
        )

    # Fallback: if size is unknown/unseekable, only read up to max_bytes+1.
    if file_size is None:
        content = await file.read(max_bytes + 1)
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="File too large",
            )
    else:
        content = await file.read()
        if len(content) > max_bytes:
            # Defensive check in case the underlying file changed or tell() was inaccurate.
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="File too large",
            )

    file_hash = import_service.compute_file_hash(content)
    existing = import_service.find_active_import_by_hash(db, session.org_id, file_hash)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "This file is already uploaded and still active "
                f"(status: {existing.status}). Cancel it or wait for completion."
            ),
        )

    try:
        preview = await import_service.preview_import_enhanced(
            db=db,
            org_id=session.org_id,
            file_content=content,
            apply_template=apply_template,
            enable_ai=enable_ai,
        )
    except import_service.ImportPreviewTooLargeError:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="File too large",
        )
    except import_service.ImportPreviewTooManyRowsError as e:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to analyze CSV: {safe_error_text(e, summary=False)}",
        )

    from app.services import audit_service

    import_record = import_service.create_import_job(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        filename=file.filename,
        total_rows=preview.total_rows,
        file_content=content,
        file_hash=file_hash,
        status="pending",
    )
    import_record.detected_encoding = preview.detected_encoding
    import_record.detected_delimiter = preview.detected_delimiter
    import_record.date_ambiguity_warnings = preview.date_ambiguity_warnings
    import_record.deduplication_stats = {
        "total": preview.total_rows,
        "new_records": preview.new_records,
        "duplicates": preview.duplicate_details,
        "duplicate_emails_db": preview.duplicate_emails_db,
        "duplicate_emails_csv": preview.duplicate_emails_csv,
    }
    # Store original suggestions for learning (post-auto, pre-user correction)
    import_record.original_suggestions_snapshot = [
        {
            "csv_column": s.csv_column,
            "suggested_field": s.suggested_field,
            "confidence": s.confidence,
            "reason": s.reason,
            "transformation": s.transformation,
            "default_action": s.default_action,
        }
        for s in preview.column_suggestions
    ]
    db.commit()

    audit_service.log_phi_access(
        db=db,
        org_id=session.org_id,
        user_id=session.user_id,
        target_type="surrogate_import_preview_enhanced",
        target_id=None,
        request=request,
        details={
            "total_rows": preview.total_rows,
            "detected_encoding": preview.detected_encoding,
            "matched_columns": preview.matched_count,
            "unmatched_columns": preview.unmatched_count,
        },
    )
    db.commit()

    return EnhancedImportPreviewResponse(
        import_id=import_record.id,
        total_rows=preview.total_rows,
        sample_rows=preview.sample_rows,
        detected_encoding=preview.detected_encoding,
        detected_delimiter=preview.detected_delimiter,
        has_header=preview.has_header,
        column_suggestions=[
            ColumnSuggestionResponse(
                csv_column=s.csv_column,
                suggested_field=s.suggested_field,
                confidence=s.confidence,
                confidence_level=s.confidence_level.value,
                transformation=s.transformation,
                sample_values=s.sample_values,
                reason=s.reason,
                warnings=s.warnings,
                default_action=s.default_action,
                needs_inversion=s.needs_inversion,
            )
            for s in preview.column_suggestions
        ],
        matched_count=preview.matched_count,
        unmatched_count=preview.unmatched_count,
        matching_templates=[
            MatchingTemplate(
                id=t["id"],
                name=t["name"],
                match_score=t["match_score"],
            )
            for t in preview.matching_templates
        ],
        available_fields=preview.available_fields,
        duplicate_emails_db=preview.duplicate_emails_db,
        duplicate_emails_csv=preview.duplicate_emails_csv,
        validation_errors=preview.validation_errors,
        date_ambiguity_warnings=preview.date_ambiguity_warnings,
        ai_available=preview.ai_available,
        # Auto-apply template results
        auto_applied_template=(
            MatchingTemplate(
                id=preview.auto_applied_template["id"],
                name=preview.auto_applied_template["name"],
                match_score=preview.auto_applied_template["match_score"],
            )
            if preview.auto_applied_template
            else None
        ),
        template_unknown_column_behavior=preview.template_unknown_column_behavior,
        # AI auto-trigger results
        ai_auto_triggered=preview.ai_auto_triggered,
        ai_mapped_columns=preview.ai_mapped_columns,
    )


# =============================================================================
# AI Mapping Assistance
# =============================================================================


class AIMapRequest(BaseModel):
    """Request for AI mapping assistance."""

    unmatched_columns: list[str]
    sample_values: dict[str, list[str]]  # column -> sample values


class AIMapResponse(BaseModel):
    """AI mapping suggestions."""

    suggestions: list[ColumnSuggestionResponse]


@router.post(
    "/ai-map",
    response_model=AIMapResponse,
    dependencies=[Depends(require_csrf_header), Depends(require_permission(P.AI_USE))],
)
async def get_ai_mapping_suggestions(
    data: AIMapRequest,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """
    Get AI-powered column mapping suggestions.

    This is opt-in - called when user clicks "Get AI Help".
    Only analyzes unmatched columns.
    PII is masked before sending to AI.
    """
    from app.services.import_ai_mapper_service import ai_suggest_mappings, is_ai_available
    from app.services.import_detection_service import ColumnSuggestion, ConfidenceLevel

    if not is_ai_available(db, session.org_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="AI is not enabled for this organization",
        )

    # Build ColumnSuggestion objects from request
    unmatched = [
        ColumnSuggestion(
            csv_column=col,
            suggested_field=None,
            confidence=0,
            confidence_level=ConfidenceLevel.NONE,
            transformation=None,
            sample_values=data.sample_values.get(col, [])[:5],
            reason="User requested AI analysis",
        )
        for col in data.unmatched_columns
    ]

    # Get AI suggestions
    suggestions = await ai_suggest_mappings(
        db=db,
        org_id=session.org_id,
        unmatched_columns=unmatched,
    )

    return AIMapResponse(
        suggestions=[
            ColumnSuggestionResponse(
                csv_column=s.csv_column,
                suggested_field=s.suggested_field,
                confidence=s.confidence,
                confidence_level=s.confidence_level.value,
                transformation=s.transformation,
                sample_values=s.sample_values,
                reason=s.reason,
                warnings=s.warnings,
                default_action=s.default_action,
                needs_inversion=s.needs_inversion,
            )
            for s in suggestions
        ]
    )


@router.post(
    "/ai-map/stream",
    dependencies=[Depends(require_csrf_header), Depends(require_permission(P.AI_USE))],
)
async def get_ai_mapping_suggestions_stream(
    data: AIMapRequest,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
) -> StreamingResponse:
    """Stream AI-powered column mapping suggestions via SSE."""
    from app.services.ai_prompt_registry import get_prompt
    from app.services.ai_provider import ChatMessage
    from app.services.ai_settings_service import get_ai_provider_for_org
    from app.services.import_ai_mapper_service import (
        ai_suggestion_to_column_suggestion,
        build_mapping_prompt,
        is_ai_available,
        mask_samples,
        parse_ai_response,
    )
    from app.services.import_detection_service import (
        AVAILABLE_SURROGATE_FIELDS,
        ColumnSuggestion,
        ConfidenceLevel,
    )

    if not is_ai_available(db, session.org_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="AI is not enabled for this organization",
        )

    unmatched = [
        ColumnSuggestion(
            csv_column=col,
            suggested_field=None,
            confidence=0,
            confidence_level=ConfidenceLevel.NONE,
            transformation=None,
            sample_values=data.sample_values.get(col, [])[:5],
            reason="User requested AI analysis",
        )
        for col in data.unmatched_columns
    ]

    provider = get_ai_provider_for_org(db, session.org_id, user_id=session.user_id)
    if not provider:

        async def _missing_events() -> AsyncIterator[str]:
            yield sse_preamble()
            yield format_sse("start", {"status": "thinking"})
            response = AIMapResponse(suggestions=[])
            yield format_sse("done", response.model_dump())

        return StreamingResponse(
            _missing_events(),
            media_type="text/event-stream",
            headers=STREAM_HEADERS,
        )

    columns_for_ai = []
    original_samples_map: dict[str, list[str]] = {}
    for col in unmatched:
        original_samples_map[col.csv_column] = col.sample_values
        masked_samples = mask_samples(col.sample_values)
        columns_for_ai.append({"column": col.csv_column, "samples": masked_samples})

    prompt = build_mapping_prompt(columns_for_ai, AVAILABLE_SURROGATE_FIELDS)
    messages = [
        ChatMessage(role="system", content=get_prompt("import_mapping").system),
        ChatMessage(role="user", content=prompt),
    ]

    async def event_generator() -> AsyncIterator[str]:
        yield sse_preamble()
        yield format_sse("start", {"status": "thinking"})
        content = ""
        try:
            async for chunk in provider.stream_chat(
                messages=messages, temperature=0.3, max_tokens=2000
            ):
                if chunk.text:
                    content += chunk.text
                    yield format_sse("delta", {"text": chunk.text})
        except asyncio.CancelledError:
            return
        except Exception as exc:
            for col in unmatched:
                col.reason = (
                    f"{col.reason} (AI unavailable: {provider_error_message(exc, summary=False)})"
                )
            response = AIMapResponse(
                suggestions=[
                    ColumnSuggestionResponse(
                        csv_column=s.csv_column,
                        suggested_field=s.suggested_field,
                        confidence=s.confidence,
                        confidence_level=s.confidence_level.value,
                        transformation=s.transformation,
                        sample_values=s.sample_values,
                        reason=s.reason,
                        warnings=s.warnings,
                        default_action=s.default_action,
                        needs_inversion=s.needs_inversion,
                    )
                    for s in unmatched
                ]
            )
            yield format_sse("done", response.model_dump())
            return

        ai_suggestions = parse_ai_response(content)
        ai_map = {s.column: s for s in ai_suggestions}

        updated_suggestions = []
        for col in unmatched:
            if col.csv_column in ai_map:
                ai_suggestion = ai_map[col.csv_column]
                updated = ai_suggestion_to_column_suggestion(
                    ai_suggestion,
                    original_samples_map.get(col.csv_column, []),
                )
                updated_suggestions.append(updated)
            else:
                col.reason = f"{col.reason} (AI: no suggestion)"
                updated_suggestions.append(col)

        response = AIMapResponse(
            suggestions=[
                ColumnSuggestionResponse(
                    csv_column=s.csv_column,
                    suggested_field=s.suggested_field,
                    confidence=s.confidence,
                    confidence_level=s.confidence_level.value,
                    transformation=s.transformation,
                    sample_values=s.sample_values,
                    reason=s.reason,
                    warnings=s.warnings,
                    default_action=s.default_action,
                    needs_inversion=s.needs_inversion,
                )
                for s in updated_suggestions
            ]
        )
        yield format_sse("done", response.model_dump())

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers=STREAM_HEADERS,
    )


# =============================================================================
# Approval Workflow
# =============================================================================


class ImportSubmitRequest(BaseModel):
    """Request to submit import for approval."""

    column_mappings: list[ColumnMappingItem] = Field(default_factory=list)
    unknown_column_behavior: Literal["ignore", "metadata", "warn"] = "ignore"
    save_as_template_name: str | None = None
    backdate_created_at: bool = False
    default_source: SurrogateSource | None = None
    validation_mode: Literal["skip_invalid_rows", "drop_invalid_fields"] = "skip_invalid_rows"


class ImportRetryRequest(BaseModel):
    """Optional overrides when retrying an import."""

    validation_mode: Literal["skip_invalid_rows", "drop_invalid_fields"] | None = None


@router.post(
    "/{import_id:uuid}/submit",
    response_model=ImportSubmitResponse,
    dependencies=[Depends(require_csrf_header)],
)
def submit_import_for_approval(
    import_id: UUID,
    data: ImportSubmitRequest | None = None,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """
    Submit an import for admin approval.

    The import must be in 'pending' status.
    Column mappings are saved as a snapshot for the reviewer.
    """
    import_record = import_service.get_import(db, session.org_id, import_id)
    if not import_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import not found")

    if import_record.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Import is not in pending status (current: {import_record.status})",
        )

    data = data or ImportSubmitRequest()

    # Convert mappings for service
    from app.services.import_service import ColumnMapping

    mappings = [
        ColumnMapping(
            csv_column=m.csv_column,
            surrogate_field=m.surrogate_field,
            transformation=m.transformation,
            action=m.action,
            custom_field_key=m.custom_field_key,
        )
        for m in data.column_mappings
    ]

    dedup_stats = import_record.deduplication_stats or {
        "total": import_record.total_rows,
        "new_records": import_record.total_rows,
        "duplicates": [],
        "duplicate_emails_db": 0,
        "duplicate_emails_csv": 0,
    }

    try:
        updated = import_service.submit_for_approval(
            db=db,
            org_id=session.org_id,
            import_id=import_id,
            column_mappings=mappings,
            dedup_stats=dedup_stats,
            unknown_column_behavior=data.unknown_column_behavior,
            backdate_created_at=data.backdate_created_at,
            default_source=data.default_source,
            validation_mode=data.validation_mode,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # Optionally save as template
    if data.save_as_template_name:
        from app.services import import_template_service

        import_template_service.create_template(
            db=db,
            org_id=session.org_id,
            user_id=session.user_id,
            name=data.save_as_template_name,
            description=f"Created from import {import_record.filename}",
            is_default=False,
            encoding=import_record.detected_encoding or "auto",
            delimiter=import_record.detected_delimiter or "auto",
            has_header=True,
            column_mappings=[m.model_dump() for m in data.column_mappings],
            transformations=None,
            unknown_column_behavior=data.unknown_column_behavior,
        )

    return ImportSubmitResponse(
        import_id=updated.id,
        status=updated.status,
        deduplication_stats=updated.deduplication_stats or dedup_stats,
    )


@router.post(
    "/{import_id:uuid}/approve",
    response_model=ImportApprovalResponse,
    dependencies=[
        Depends(require_csrf_header),
        Depends(require_record_creation("surrogates", v2_only=True)),
    ],
)
def approve_import(
    import_id: UUID,
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(POLICIES["org_settings"].default)
    ),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """
    Approve an import for execution.

    Requires manage_org permission. After approval, the import will be queued for processing.
    """
    import_record = import_service.get_import(db, session.org_id, import_id)
    if not import_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import not found")

    try:
        updated = import_service.approve_import(
            db=db,
            org_id=session.org_id,
            import_id=import_id,
            approved_by_user_id=session.user_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # Queue background job for processing
    job, already_queued = import_service.queue_import_job(
        db=db,
        org_id=session.org_id,
        import_record=import_record,
        dedupe_action="skip",
        use_mappings=True,
        unknown_column_behavior=import_record.unknown_column_behavior,
    )

    return ImportApprovalResponse(
        import_id=updated.id,
        status=updated.status,
        message="Import already queued"
        if already_queued
        else "Import approved and queued for processing",
    )


@router.post(
    "/{import_id:uuid}/retry",
    response_model=ImportActionResponse,
    dependencies=[
        Depends(require_csrf_header),
        Depends(require_record_creation("surrogates", v2_only=True)),
    ],
)
def retry_import(
    import_id: UUID,
    data: ImportRetryRequest | None = None,
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(POLICIES["org_settings"].default)
    ),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Retry a failed/approved import by queueing a new job."""
    import_record = import_service.get_import(db, session.org_id, import_id)
    if not import_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import not found")

    if data and data.validation_mode:
        import_record.validation_mode = import_service._normalize_validation_mode(
            data.validation_mode
        )
        db.commit()

    try:
        job, already_queued = import_service.queue_import_job(
            db=db,
            org_id=session.org_id,
            import_record=import_record,
            dedupe_action="skip",
            use_mappings=True,
            unknown_column_behavior=import_record.unknown_column_behavior,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    return ImportActionResponse(
        import_id=import_record.id,
        status=import_record.status,
        job_id=job.id,
        message="Import already queued" if already_queued else "Import queued for processing",
    )


@router.post(
    "/{import_id:uuid}/run-inline",
    response_model=ImportActionResponse,
    dependencies=[
        Depends(require_csrf_header),
        Depends(require_record_creation("surrogates", v2_only=True)),
    ],
)
def run_import_inline(
    import_id: UUID,
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(POLICIES["org_settings"].default)
    ),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Run an approved import inline (no background worker)."""
    try:
        import_record = import_service.run_import_inline(db, session.org_id, import_id)
    except ValueError as e:
        detail = str(e)
        if detail == "Import not found":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)

    return ImportActionResponse(
        import_id=import_record.id,
        status=import_record.status,
        message="Import processed inline",
    )


@router.post(
    "/{import_id:uuid}/reject",
    response_model=ImportApprovalResponse,
    dependencies=[Depends(require_csrf_header)],
)
def reject_import(
    import_id: UUID,
    data: ImportRejectRequest,
    session: Annotated[UserSession, "fastapi_param"] = Depends(
        require_permission(POLICIES["org_settings"].default)
    ),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """
    Reject an import with a reason.

    Requires manage_org permission.
    """
    import_record = import_service.get_import(db, session.org_id, import_id)
    if not import_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Import not found")

    try:
        updated = import_service.reject_import(
            db=db,
            org_id=session.org_id,
            import_id=import_id,
            rejected_by_user_id=session.user_id,
            reason=data.reason,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return ImportApprovalResponse(
        import_id=updated.id,
        status=updated.status,
        rejection_reason=updated.rejection_reason,
        message=f"Import rejected: {data.reason}",
    )


@router.delete(
    "/{import_id:uuid}",
    response_model=ImportActionResponse,
    dependencies=[Depends(require_csrf_header)],
)
def cancel_import(
    import_id: UUID,
    session: Annotated[UserSession, "fastapi_param"] = Depends(get_current_session),
    db: Annotated[Session, "fastapi_param"] = Depends(get_db),
):
    """Cancel an import request and remove it from history."""
    try:
        import_record = import_service.cancel_import(db, session.org_id, import_id)
    except ValueError as e:
        detail = str(e)
        if detail == "Import not found":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)

    return ImportActionResponse(
        import_id=import_record.id,
        status=import_record.status,
        message="Import cancelled",
    )
