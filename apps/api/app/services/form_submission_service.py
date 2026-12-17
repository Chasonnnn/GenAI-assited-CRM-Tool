"""Form submission service for submissions and review flows."""

import logging
import mimetypes
import re
import uuid
import zipfile
from datetime import UTC, date, datetime, timedelta
from typing import Any

from email_validator import validate_email
from fastapi import UploadFile
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.safe_errors import exception_summary, safe_error_text
from app.db.enums import (
    AuditEventType,
    FormSubmissionStatus,
    IntakeLeadStatus,
    JobStatus,
    JobType,
    SurrogateActivityType,
    WorkflowTriggerType,
)
from app.db.models import (
    Donor,
    Form,
    FormFieldMapping,
    FormSubmission,
    FormSubmissionFile,
    IntakeLead,
    Job,
    Surrogate,
)
from app.schemas.forms import FormField, FormFieldColumn, FormFieldCondition, FormSchema
from app.schemas.surrogate import SurrogateUpdate
from app.services import job_service, medical_record_service
from app.services.attachment_service import (
    calculate_checksum,
    generate_signed_url,
    register_storage_cleanup_on_rollback,
    sanitize_upload_content,
    store_file,
    strip_exif_data,
)
from app.services.import_transformers import transform_height_flexible
from app.services.surrogate_input_normalization_service import (
    FORM_SURROGATE_FIELD_TYPES,
    coerce_surrogate_field_value,
)
from app.utils.normalization import normalize_phone

DONOR_LEAD_KINDS = {"egg_donor", "sperm_donor"}
DEFAULT_MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
DEFAULT_MAX_FILE_COUNT = 10
PER_FILE_FIELD_MAX_COUNT = 5
DEFAULT_TOKEN_EXPIRES_IN_DAYS = 14

# Extensions that are always blocked for security
BLOCKED_EXTENSIONS = {
    "exe",
    "dll",
    "com",
    "bat",
    "cmd",
    "sh",
    "vbs",
    "js",
    "jsp",
    "php",
    "pl",
    "py",
    "cgi",
    "ps1",
    "jar",
    "msi",
}

# If a form doesn't explicitly configure allowed MIME types, fall back to a safe default.
# This is intentionally restrictive; public uploads should never be "allow anything".
DEFAULT_ALLOWED_FORM_UPLOAD_MIME_TYPES: list[str] = [
    "application/pdf",
    "image/png",
    "image/jpeg",
    "text/csv",
    "application/csv",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "video/mp4",
    "video/quicktime",
]

# Extension allowlist for form submission uploads. Always enforce this to avoid
# accidentally allowing executables/scripts when a form's allowed_mime_types is unset
# or overly broad (e.g. "application/*").
_FORM_UPLOAD_EXTENSION_TO_MIME_TYPES: dict[str, tuple[str, ...]] = {
    "pdf": ("application/pdf",),
    "png": ("image/png",),
    "jpg": ("image/jpeg",),
    "jpeg": ("image/jpeg",),
    "csv": ("text/csv", "application/csv", "application/vnd.ms-excel"),
    "doc": ("application/msword",),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document",),
    "xls": ("application/vnd.ms-excel",),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",),
    "mp4": ("video/mp4",),
    "mov": ("video/quicktime",),
}

_MIME_TYPE_ALIASES: dict[str, str] = {
    # Non-standard but commonly seen in the wild.
    "image/jpg": "image/jpeg",
}
_CUSTOM_TEXT_LIKE_MIME_TYPES = {
    "application/json",
    "application/xml",
    "application/yaml",
    "application/x-yaml",
}


REQUIRED_SHARED_INTAKE_SURROGATE_FIELDS = ("full_name", "date_of_birth", "phone", "email")
CRITICAL_SURROGATE_FIELDS = frozenset(REQUIRED_SHARED_INTAKE_SURROGATE_FIELDS)
_SURROGATE_FIELD_LABEL_OVERRIDES: dict[str, str] = {
    "full_name": "Full Name",
    "date_of_birth": "Date of Birth",
    "height_ft": "Height (ft)",
    "weight_lb": "Weight (lb)",
    "weight_kg": "Weight (kg)",
    "weight_lbs": "Weight (lbs)",
    "is_age_eligible": "Age Eligible",
    "is_citizen_or_pr": "US Citizen/PR",
    "is_non_smoker": "Non-Smoker",
    "journey_timing_preference": "Journey Timing",
    "num_csections": "Number of C-Sections",
}

logger = logging.getLogger(__name__)


def parse_schema(schema_json: dict[str, Any]) -> FormSchema:
    return FormSchema.model_validate(schema_json)


def flatten_fields(schema: FormSchema) -> dict[str, FormField]:
    fields: dict[str, FormField] = {}
    for page in schema.pages:
        for field in page.fields:
            if field.key in fields:
                raise ValueError(f"Duplicate field key: {field.key}")
            fields[field.key] = field
    return fields


def list_field_mappings(db: Session, form_id: uuid.UUID) -> list[FormFieldMapping]:
    return (
        db.query(FormFieldMapping)
        .filter(FormFieldMapping.form_id == form_id)
        .order_by(FormFieldMapping.field_key.asc())
        .all()
    )


def _humanize_surrogate_field_name(field_name: str) -> str:
    if field_name in _SURROGATE_FIELD_LABEL_OVERRIDES:
        return _SURROGATE_FIELD_LABEL_OVERRIDES[field_name]
    return field_name.replace("_", " ").title()


def list_surrogate_mapping_options() -> list[dict[str, Any]]:
    preferred_order = REQUIRED_SHARED_INTAKE_SURROGATE_FIELDS
    ordered_fields: list[str] = []
    seen: set[str] = set()
    for field in preferred_order:
        if field in FORM_SURROGATE_FIELD_TYPES and field not in seen:
            ordered_fields.append(field)
            seen.add(field)
    for field in sorted(FORM_SURROGATE_FIELD_TYPES.keys()):
        if field not in seen:
            ordered_fields.append(field)
            seen.add(field)

    return [
        {
            "value": field_name,
            "label": _humanize_surrogate_field_name(field_name),
            "is_critical": field_name in CRITICAL_SURROGATE_FIELDS,
        }
        for field_name in ordered_fields
    ]


def list_form_submissions(
    db: Session,
    org_id: uuid.UUID,
    form_id: uuid.UUID,
    status: str | None = None,
    match_status: str | None = None,
    source_mode: str | None = None,
    limit: int | None = 200,
    *,
    session=None,
) -> list[FormSubmission]:
    query = db.query(FormSubmission).filter(
        FormSubmission.organization_id == org_id,
        FormSubmission.form_id == form_id,
    )
    if session is not None:
        from app.services import form_submission_access

        query = query.filter(form_submission_access.visibility_filter(db, session))
    if status:
        query = query.filter(FormSubmission.status == status)
    if match_status:
        query = query.filter(FormSubmission.match_status == match_status)
    if source_mode:
        query = query.filter(FormSubmission.source_mode == source_mode)
    query = query.order_by(FormSubmission.submitted_at.desc())
    if limit and limit > 0:
        query = query.limit(limit)
    return query.all()


def get_donor_numbers_for_submissions(
    db: Session,
    org_id: uuid.UUID,
    submissions: list[FormSubmission],
) -> dict[uuid.UUID, str]:
    """Resolve linked donor display identifiers without cross-organization traversal."""
    donor_ids = {submission.donor_id for submission in submissions if submission.donor_id}
    if not donor_ids:
        return {}
    return {
        donor_id: donor_number
        for donor_id, donor_number in db.query(Donor.id, Donor.donor_number)
        .filter(
            Donor.organization_id == org_id,
            Donor.id.in_(donor_ids),
        )
        .all()
    }


def list_donor_submissions(
    db: Session,
    org_id: uuid.UUID,
    donor_id: uuid.UUID,
    *,
    session=None,
) -> list[tuple[FormSubmission, str]]:
    """Applications linked to one donor, newest first, with their form names."""
    query = (
        db.query(FormSubmission, Form.name)
        .join(
            Form,
            (Form.id == FormSubmission.form_id) & (Form.organization_id == org_id),
        )
        .filter(
            FormSubmission.organization_id == org_id,
            FormSubmission.donor_id == donor_id,
        )
    )
    if session is not None:
        from app.services import form_submission_access

        query = query.filter(form_submission_access.visibility_filter(db, session))
    return [
        (submission, form_name)
        for submission, form_name in query.order_by(FormSubmission.submitted_at.desc()).all()
    ]


def get_submission_by_surrogate(
    db: Session, org_id: uuid.UUID, form_id: uuid.UUID, surrogate_id: uuid.UUID
) -> FormSubmission | None:
    return (
        db.query(FormSubmission)
        .filter(
            FormSubmission.organization_id == org_id,
            FormSubmission.form_id == form_id,
            FormSubmission.surrogate_id == surrogate_id,
        )
        .first()
    )


def get_submission(
    db: Session, org_id: uuid.UUID, submission_id: uuid.UUID
) -> FormSubmission | None:
    return (
        db.query(FormSubmission)
        .filter(
            FormSubmission.organization_id == org_id,
            FormSubmission.id == submission_id,
        )
        .first()
    )


def get_latest_submission_for_surrogate(
    db: Session, org_id: uuid.UUID, surrogate_id: uuid.UUID
) -> FormSubmission | None:
    """Get the most recently submitted form submission for a surrogate (org-scoped)."""
    return (
        db.query(FormSubmission)
        .filter(
            FormSubmission.organization_id == org_id,
            FormSubmission.surrogate_id == surrogate_id,
        )
        .order_by(FormSubmission.submitted_at.desc())
        .first()
    )


def list_submission_files(
    db: Session, org_id: uuid.UUID, submission_id: uuid.UUID
) -> list[FormSubmissionFile]:
    return (
        db.query(FormSubmissionFile)
        .filter(
            FormSubmissionFile.organization_id == org_id,
            FormSubmissionFile.submission_id == submission_id,
            FormSubmissionFile.deleted_at.is_(None),
        )
        .order_by(FormSubmissionFile.created_at.asc())
        .all()
    )


def get_submission_file(
    db: Session, org_id: uuid.UUID, submission_id: uuid.UUID, file_id: uuid.UUID
) -> FormSubmissionFile | None:
    return (
        db.query(FormSubmissionFile)
        .filter(
            FormSubmissionFile.organization_id == org_id,
            FormSubmissionFile.submission_id == submission_id,
            FormSubmissionFile.id == file_id,
            FormSubmissionFile.deleted_at.is_(None),
        )
        .first()
    )


def get_submission_file_by_storage_key(
    db: Session,
    org_id: uuid.UUID,
    storage_key: str,
) -> FormSubmissionFile | None:
    return (
        db.query(FormSubmissionFile)
        .filter(
            FormSubmissionFile.organization_id == org_id,
            FormSubmissionFile.storage_key == storage_key,
            FormSubmissionFile.deleted_at.is_(None),
        )
        .first()
    )


def add_submission_file(
    db: Session,
    org_id: uuid.UUID,
    submission: FormSubmission,
    file: UploadFile,
    field_key: str | None,
    user_id: uuid.UUID,
) -> FormSubmissionFile:
    """Add a file to an existing submission (staff edit mode)."""
    form = db.query(Form).filter(Form.id == submission.form_id).first()
    if not form:
        raise ValueError("Form not found")

    validated_content_type = _validate_file(form, file)

    schema_json = submission.schema_snapshot or form.published_schema_json
    if not schema_json:
        raise ValueError("Submission schema missing")

    schema = parse_schema(schema_json)
    file_fields = _get_file_fields(schema)
    resolved_keys = _resolve_file_field_keys(
        file_fields=file_fields,
        files=[file],
        file_field_keys=[field_key] if field_key else None,
    )
    resolved_field_key = resolved_keys[0] if resolved_keys else None

    file_count_filters = (
        FormSubmissionFile.organization_id == org_id,
        FormSubmissionFile.submission_id == submission.id,
        FormSubmissionFile.deleted_at.is_(None),
    )

    if resolved_field_key:
        existing_count, existing_field_count = db.execute(
            select(
                func.count(FormSubmissionFile.id),
                func.count(FormSubmissionFile.id).filter(
                    FormSubmissionFile.field_key == resolved_field_key
                ),
            ).where(*file_count_filters)
        ).one()
        if existing_field_count >= PER_FILE_FIELD_MAX_COUNT:
            # Use direct indexing so static type checkers don't treat `.get()` as optional.
            label = (
                file_fields[resolved_field_key].label if resolved_field_key in file_fields else None
            )
            label_text = label or resolved_field_key
            raise ValueError(f"Maximum {PER_FILE_FIELD_MAX_COUNT} files allowed for {label_text}")
    else:
        existing_count = (
            db.scalar(select(func.count(FormSubmissionFile.id)).where(*file_count_filters)) or 0
        )
    max_count = form.max_file_count or DEFAULT_MAX_FILE_COUNT
    if existing_count >= max_count:
        raise ValueError(f"Maximum {max_count} files allowed")

    scan_enabled = getattr(settings, "ATTACHMENT_SCAN_ENABLED", False)
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    checksum = calculate_checksum(file.file)
    processed_file = strip_exif_data(file.file, validated_content_type)
    ext = file.filename.rsplit(".", 1)[-1].lower() if file.filename else ""
    suffix = f".{ext}" if ext else ""
    storage_key = (
        f"{submission.organization_id}/form-submissions/{submission.id}/{uuid.uuid4()}{suffix}"
    )

    store_file(storage_key, processed_file, validated_content_type)
    register_storage_cleanup_on_rollback(db, storage_key)

    record = FormSubmissionFile(
        organization_id=submission.organization_id,
        submission_id=submission.id,
        filename=file.filename or "upload",
        field_key=resolved_field_key,
        storage_key=storage_key,
        content_type=validated_content_type,
        file_size=file_size,
        checksum_sha256=checksum,
        scan_status="pending" if scan_enabled else "clean",
        quarantined=False,
    )
    db.add(record)

    from app.services import audit_service

    audit_service.log_event(
        db=db,
        org_id=org_id,
        event_type=AuditEventType.ATTACHMENT_UPLOADED,
        actor_user_id=user_id,
        target_type="form_submission_file",
        target_id=record.id,
        details={
            "submission_id": str(submission.id),
            "surrogate_id": str(submission.surrogate_id),
            "filename": record.filename,
        },
    )

    db.flush()

    if scan_enabled:
        ensure_submission_file_scan_job(
            db=db,
            org_id=org_id,
            submission_file_id=record.id,
            commit=False,
        )
    return record


def ensure_submission_file_scan_job(
    db: Session,
    org_id: uuid.UUID,
    submission_file_id: uuid.UUID,
    *,
    commit: bool = False,
) -> bool:
    """Ensure a pending/running scan job exists for a form submission file."""
    from app.services import scan_dispatch_service

    submission_file_id_str = str(submission_file_id)
    now = datetime.now(UTC)
    stale_after_seconds = scan_dispatch_service.scan_stale_lease_seconds()
    in_flight_jobs = (
        db.query(Job)
        .filter(
            Job.organization_id == org_id,
            Job.job_type == JobType.FORM_SUBMISSION_FILE_SCAN.value,
            Job.status.in_([JobStatus.PENDING.value, JobStatus.RUNNING.value]),
        )
        .all()
    )
    for job in in_flight_jobs:
        payload = job.payload or {}
        if payload.get("submission_file_id") == submission_file_id_str:
            if job.status == JobStatus.RUNNING.value:
                return job_service.recover_stale_running_job(
                    db,
                    job=job,
                    stale_before=now - timedelta(seconds=stale_after_seconds),
                    recovered_at=now,
                    error=(
                        "Recovered stale form submission file scan job after exceeding "
                        f"{stale_after_seconds}s lease"
                    ),
                    commit=commit,
                )
            return False

    job_service.enqueue_job(
        db=db,
        org_id=org_id,
        job_type=JobType.FORM_SUBMISSION_FILE_SCAN,
        payload={"submission_file_id": submission_file_id_str},
        run_at=now,
        commit=commit,
    )
    return True


def dispatch_submission_file_scan_if_needed(
    db: Session,
    org_id: uuid.UUID,
    submission_file_id: uuid.UUID,
) -> bool:
    """Directly dispatch a dedicated scan for a form submission file when needed."""
    from app.services import scan_dispatch_service

    submission_file_id_str = str(submission_file_id)
    now = datetime.now(UTC)
    stale_after_seconds = scan_dispatch_service.scan_stale_lease_seconds()

    jobs = (
        db.query(Job)
        .filter(
            Job.organization_id == org_id,
            Job.job_type == JobType.FORM_SUBMISSION_FILE_SCAN.value,
            Job.status.in_([JobStatus.PENDING.value, JobStatus.RUNNING.value]),
        )
        .order_by(Job.created_at.desc())
        .all()
    )

    selected_job: Job | None = None
    for candidate in jobs:
        payload = candidate.payload or {}
        if payload.get("submission_file_id") != submission_file_id_str:
            continue
        selected_job = candidate
        break

    if selected_job is None:
        selected_job = job_service.enqueue_job(
            db=db,
            org_id=org_id,
            job_type=JobType.FORM_SUBMISSION_FILE_SCAN,
            payload={"submission_file_id": submission_file_id_str},
            run_at=now,
            commit=True,
        )
    elif selected_job.status == JobStatus.PENDING.value and selected_job.run_at > now:
        selected_job.run_at = now
        db.flush()
    elif selected_job.status == JobStatus.RUNNING.value:
        recovered = job_service.recover_stale_running_job(
            db,
            job=selected_job,
            stale_before=now - timedelta(seconds=stale_after_seconds),
            recovered_at=now,
            error=(
                "Recovered stale form submission file scan job after exceeding "
                f"{stale_after_seconds}s lease"
            ),
            commit=True,
        )
        if not recovered:
            return False

    if not scan_dispatch_service.remote_scan_dispatch_configured():
        return False

    claimed_job = job_service.claim_job_for_dispatch(db, selected_job.id)
    if claimed_job is None:
        return False

    try:
        if claimed_job.claim_token is None:
            raise RuntimeError("Form submission scan job is missing claim identity")
        scan_dispatch_service.dispatch_form_submission_file_scan_job_sync(
            job_id=claimed_job.id,
            submission_file_id=submission_file_id,
            claim_token=claimed_job.claim_token,
        )
    except scan_dispatch_service.ScanDispatchAmbiguousError:
        logger.warning(
            "Form submission scan dispatch outcome is unknown; preserving claim job_id=%s",
            claimed_job.id,
        )
        return True
    except Exception as exc:
        job_service.mark_job_failed(db, claimed_job, safe_error_text(exc))
        logger.error(
            "Failed to dispatch dedicated submission file scan job %s for file %s error=%s",
            claimed_job.id,
            submission_file_id,
            exception_summary(exc),
        )
        return False

    return True


def soft_delete_submission_file(
    db: Session,
    org_id: uuid.UUID,
    submission: FormSubmission,
    file_record: FormSubmissionFile,
    user_id: uuid.UUID,
) -> bool:
    """Soft-delete a submission file (staff edit mode)."""
    if file_record.deleted_at is not None:
        return False

    filename = file_record.filename

    file_record.deleted_at = datetime.now(UTC)
    file_record.deleted_by_user_id = user_id

    from app.services import audit_service

    audit_service.log_event(
        db=db,
        org_id=org_id,
        event_type=AuditEventType.ATTACHMENT_DELETED,
        actor_user_id=user_id,
        target_type="form_submission_file",
        target_id=file_record.id,
        details={
            "submission_id": str(submission.id),
            "surrogate_id": str(submission.surrogate_id),
            "donor_id": str(submission.donor_id) if submission.donor_id else None,
            "filename": filename,
        },
    )

    db.flush()
    return True


def get_submission_file_download_url(
    db: Session,
    org_id: uuid.UUID,
    submission: FormSubmission,
    file_record: FormSubmissionFile,
    user_id: uuid.UUID,
) -> str | None:
    if file_record.scan_status in ("infected", "error"):
        return None
    if getattr(settings, "ATTACHMENT_SCAN_ENABLED", False) and file_record.scan_status != "clean":
        return None

    ext = file_record.filename.rsplit(".", 1)[-1].lower() if "." in file_record.filename else ""
    from app.services import audit_service

    audit_service.log_event(
        db=db,
        org_id=org_id,
        event_type=AuditEventType.FORM_SUBMISSION_FILE_DOWNLOADED,
        actor_user_id=user_id,
        target_type="form_submission_file",
        target_id=file_record.id,
        details={
            "surrogate_id": str(submission.surrogate_id) if submission.surrogate_id else None,
            "donor_id": str(submission.donor_id) if submission.donor_id else None,
            "submission_id": str(submission.id),
            "file_ext": ext,
            "file_size": file_record.file_size,
        },
    )
    db.flush()

    return generate_signed_url(file_record.storage_key)


def mark_submission_file_scanned(
    db: Session, file_id: uuid.UUID, status: str
) -> FormSubmissionFile | None:
    record = db.query(FormSubmissionFile).filter(FormSubmissionFile.id == file_id).first()
    if not record:
        return None
    record.scan_status = status
    record.quarantined = status in ("infected", "error")
    db.flush()
    if status not in ("clean", "infected"):
        return record
    from app.services import donor_intake_service

    submission = (
        db.query(FormSubmission)
        .filter(
            FormSubmission.organization_id == record.organization_id,
            FormSubmission.id == record.submission_id,
        )
        .first()
    )
    if not submission:
        return record
    if status == "clean":
        donor_intake_service.enqueue_promotion(db, submission=submission)
        donor_intake_service.apply_linked_photo_after_scan(db, submission)
    elif donor_intake_service.is_profile_photo(db, submission, record.id):
        donor_intake_service.hold_for_photo_review(db, submission)
    return record


# Transient scanner failures retry after these delays before the file is marked "error".
SUBMISSION_FILE_SCAN_RETRY_DELAYS_SECONDS = (60, 300, 900)


def _in_flight_submission_file_scan_jobs(
    db: Session, org_id: uuid.UUID, submission_file_id: uuid.UUID
) -> list[Job]:
    return (
        db.query(Job)
        .filter(
            Job.organization_id == org_id,
            Job.job_type == JobType.FORM_SUBMISSION_FILE_SCAN.value,
            Job.status.in_([JobStatus.PENDING.value, JobStatus.RUNNING.value]),
            Job.payload["submission_file_id"].as_string() == str(submission_file_id),
        )
        .all()
    )


def schedule_submission_file_scan_retry(db: Session, file_id: uuid.UUID) -> bool:
    """Keep a transiently failed scan pending and enqueue the next attempt; caller commits.

    Returns False when the attempts are exhausted and the caller must mark the file "error".
    """
    record = (
        db.query(FormSubmissionFile)
        .filter(FormSubmissionFile.id == file_id)
        .with_for_update()
        .populate_existing()
        .first()
    )
    if record is None or record.scan_status != "pending":
        return False
    jobs = _in_flight_submission_file_scan_jobs(db, record.organization_id, record.id)
    if any(job.status == JobStatus.PENDING.value for job in jobs):
        return True
    # The running job is the attempt that just failed; a rescan starts again at attempt 1.
    attempt = max(
        (
            int((job.payload or {}).get("scan_attempt") or 1)
            for job in jobs
            if job.status == JobStatus.RUNNING.value
        ),
        default=1,
    )
    if attempt > len(SUBMISSION_FILE_SCAN_RETRY_DELAYS_SECONDS):
        return False
    job_service.enqueue_job(
        db=db,
        org_id=record.organization_id,
        job_type=JobType.FORM_SUBMISSION_FILE_SCAN,
        payload={"submission_file_id": str(record.id), "scan_attempt": attempt + 1},
        run_at=datetime.now(UTC)
        + timedelta(seconds=SUBMISSION_FILE_SCAN_RETRY_DELAYS_SECONDS[attempt - 1]),
        commit=False,
    )
    return True


def request_submission_file_rescan(
    db: Session,
    *,
    submission: FormSubmission,
    file_record: FormSubmissionFile,
    user_id: uuid.UUID,
) -> FormSubmissionFile:
    """Reset a file whose scan failed and queue a fresh bounded scan cycle."""
    from app.services import audit_service

    record = (
        db.query(FormSubmissionFile)
        .filter(
            FormSubmissionFile.organization_id == submission.organization_id,
            FormSubmissionFile.submission_id == submission.id,
            FormSubmissionFile.id == file_record.id,
            FormSubmissionFile.deleted_at.is_(None),
        )
        .with_for_update()
        .populate_existing()
        .first()
    )
    if record is None:
        raise LookupError("File not found")
    if record.scan_status != "error":
        raise ValueError("Only files whose scan failed can be rescanned")
    try:
        record.scan_status = "pending"
        record.quarantined = False
        audit_service.log_event(
            db=db,
            org_id=submission.organization_id,
            event_type=AuditEventType.FORM_SUBMISSION_FILE_RESCAN_REQUESTED,
            actor_user_id=user_id,
            target_type="form_submission_file",
            target_id=record.id,
            details={"submission_id": str(submission.id)},
        )
        ensure_submission_file_scan_job(db, submission.organization_id, record.id, commit=False)
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(record)
    return record


def _fire_review_workflows(
    db: Session, submission: FormSubmission, trigger_type: WorkflowTriggerType
) -> None:
    """Run Application Approved/Rejected workflows after the review committed."""
    from app.services import workflow_side_effects, workflow_triggers

    submission_id = submission.id
    org_id = submission.organization_id
    workflow_side_effects.run_post_commit_trigger(
        db,
        org_id=org_id,
        load=lambda session: (
            session.query(FormSubmission)
            .filter(FormSubmission.id == submission_id, FormSubmission.organization_id == org_id)
            .one_or_none()
        ),
        trigger=lambda session, entity: workflow_triggers.trigger_form_submission_reviewed(
            session, entity, trigger_type
        ),
        integration_key=trigger_type.value,
        title="Application review workflow trigger failed",
        details={"submission_id": str(submission_id), "trigger_type": trigger_type.value},
    )


def _approve_donor_submission(
    db: Session,
    submission: FormSubmission,
    reviewer_id: uuid.UUID,
    review_notes: str | None,
) -> FormSubmission:
    from app.services import audit_service, donor_intake_service

    submission = (
        db.query(FormSubmission)
        .filter(
            FormSubmission.organization_id == submission.organization_id,
            FormSubmission.id == submission.id,
        )
        .with_for_update()
        .populate_existing()
        .one()
    )
    if submission.status != FormSubmissionStatus.PENDING_REVIEW.value:
        raise ValueError("Submission is not pending review")
    if not submission.donor_id:
        raise ValueError("Submission is not linked to a donor")
    donor = (
        db.query(Donor)
        .filter(
            Donor.organization_id == submission.organization_id,
            Donor.id == submission.donor_id,
        )
        .with_for_update()
        .populate_existing()
        .first()
    )
    if not donor:
        raise ValueError("Donor not found")
    try:
        donor_intake_service.apply_linked_submission(
            db, submission=submission, donor=donor, actor_user_id=reviewer_id
        )
        donor_intake_service.mark_submission_approved(submission, reviewer_id=reviewer_id)
        submission.review_notes = review_notes
        audit_service.log_event(
            db=db,
            org_id=submission.organization_id,
            event_type=AuditEventType.FORM_SUBMISSION_APPROVED,
            actor_user_id=reviewer_id,
            target_type="form_submission",
            target_id=submission.id,
            details={"form_id": str(submission.form_id), "donor_id": str(donor.id)},
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(submission)
    _fire_review_workflows(db, submission, WorkflowTriggerType.FORM_SUBMISSION_APPROVED)
    return submission


def approve_submission(
    db: Session,
    submission: FormSubmission,
    reviewer_id: uuid.UUID,
    review_notes: str | None,
) -> FormSubmission:
    if submission.lead_kind in DONOR_LEAD_KINDS:
        return _approve_donor_submission(db, submission, reviewer_id, review_notes)
    if submission.status != FormSubmissionStatus.PENDING_REVIEW.value:
        raise ValueError("Submission is not pending review")
    if not submission.surrogate_id:
        raise ValueError("Submission is not linked to a surrogate")

    surrogate = db.query(Surrogate).filter(Surrogate.id == submission.surrogate_id).first()
    if not surrogate:
        raise ValueError("Surrogate not found")

    mappings = _get_submission_mappings(db, submission)
    updates, medical_values = medical_record_service.split_legacy_values(
        _build_surrogate_updates(submission, mappings)
    )

    if updates:
        from app.services import surrogate_service

        surrogate_update = SurrogateUpdate(**updates)
        surrogate_service.update_surrogate(
            db=db,
            surrogate=surrogate,
            data=surrogate_update,
            user_id=reviewer_id,
            org_id=submission.organization_id,
            commit=False,
        )
    _apply_medical_values(db, submission, surrogate, reviewer_id, medical_values)

    now = datetime.now(UTC)
    submission.status = FormSubmissionStatus.APPROVED.value
    submission.reviewed_at = now
    submission.reviewed_by_user_id = reviewer_id
    submission.review_notes = review_notes
    submission.applied_at = now

    from app.services import audit_service

    audit_service.log_event(
        db=db,
        org_id=submission.organization_id,
        event_type=AuditEventType.FORM_SUBMISSION_APPROVED,
        actor_user_id=reviewer_id,
        target_type="form_submission",
        target_id=submission.id,
        details={
            "form_id": str(submission.form_id),
            "surrogate_id": str(submission.surrogate_id),
        },
    )

    db.commit()
    db.refresh(submission)
    _fire_review_workflows(db, submission, WorkflowTriggerType.FORM_SUBMISSION_APPROVED)
    return submission


def _close_rejected_submission_lead(db: Session, submission: FormSubmission) -> None:
    """A rejected application closes its pending intake lead so it leaves promotion."""
    if not submission.intake_lead_id:
        return
    lead = (
        db.query(IntakeLead)
        .filter(
            IntakeLead.organization_id == submission.organization_id,
            IntakeLead.id == submission.intake_lead_id,
        )
        .with_for_update()
        .populate_existing()
        .first()
    )
    if lead is None or lead.status != IntakeLeadStatus.PENDING_REVIEW.value:
        return
    still_open = (
        db.query(FormSubmission.id)
        .filter(
            FormSubmission.organization_id == submission.organization_id,
            or_(
                FormSubmission.intake_lead_id == lead.id,
                FormSubmission.id == lead.form_submission_id,
            ),
            FormSubmission.id != submission.id,
            FormSubmission.status != FormSubmissionStatus.REJECTED.value,
        )
        .first()
    )
    if still_open is None:
        lead.status = IntakeLeadStatus.REJECTED.value


def reject_submission(
    db: Session,
    submission: FormSubmission,
    reviewer_id: uuid.UUID,
    review_notes: str | None,
) -> FormSubmission:
    from app.services import audit_service, form_routing_service

    submission = form_routing_service.lock_submission(db, submission.organization_id, submission.id)
    if submission.status != FormSubmissionStatus.PENDING_REVIEW.value:
        raise ValueError("Submission is not pending review")

    try:
        form_routing_service.finish_review(db, submission, reviewer_id)
        submission.status = FormSubmissionStatus.REJECTED.value
        submission.reviewed_at = datetime.now(UTC)
        submission.reviewed_by_user_id = reviewer_id
        submission.review_notes = review_notes
        _close_rejected_submission_lead(db, submission)
        audit_service.log_event(
            db=db,
            org_id=submission.organization_id,
            event_type=AuditEventType.FORM_SUBMISSION_REJECTED,
            actor_user_id=reviewer_id,
            target_type="form_submission",
            target_id=submission.id,
            details={
                "form_id": str(submission.form_id),
                **(
                    {"donor_id": str(submission.donor_id) if submission.donor_id else None}
                    if submission.lead_kind in DONOR_LEAD_KINDS
                    else {"surrogate_id": str(submission.surrogate_id)}
                ),
            },
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(submission)
    _fire_review_workflows(db, submission, WorkflowTriggerType.FORM_SUBMISSION_REJECTED)
    return submission


def update_submission_answers(
    db: Session,
    submission: FormSubmission,
    updates: list[dict[str, Any]],
    user_id: uuid.UUID,
) -> tuple[dict[str, Any], list[str]]:
    """
    Update submission answers and sync mapped case fields.

    Returns:
        Tuple of (old_values dict, list of case fields updated)
    """
    if not submission.schema_snapshot:
        raise ValueError("Submission has no schema snapshot")

    schema = parse_schema(submission.schema_snapshot)
    fields = flatten_fields(schema)
    mappings = _get_submission_mappings(db, submission)
    mapping_by_key = {m["field_key"]: m["surrogate_field"] for m in mappings}

    old_values: dict[str, Any] = {}
    new_values: dict[str, Any] = {}
    surrogate_updates: dict[str, Any] = {}
    updated_surrogate_fields: list[str] = []

    for update in updates:
        field_key = update.get("field_key")
        value = update.get("value")

        if not field_key:
            continue

        if field_key not in fields:
            raise ValueError(f"Unknown field key: {field_key}")

        field = fields[field_key]
        if value is not None and value != "":
            _validate_field_value(field, value)

        old_values[field_key] = submission.answers_json.get(field_key)
        new_values[field_key] = value

        submission.answers_json[field_key] = value

        if field_key in mapping_by_key:
            surrogate_field = mapping_by_key[field_key]
            if surrogate_field in FORM_SURROGATE_FIELD_TYPES:
                try:
                    coerced = (
                        coerce_surrogate_field_value(surrogate_field, value) if value else None
                    )
                    surrogate_updates[surrogate_field] = coerced
                    updated_surrogate_fields.append(surrogate_field)
                except ValueError:
                    pass

    from sqlalchemy.orm.attributes import flag_modified

    flag_modified(submission, "answers_json")

    surrogate_updates, medical_values = medical_record_service.split_legacy_values(
        surrogate_updates
    )
    if (surrogate_updates or medical_values) and submission.surrogate_id:
        surrogate = db.query(Surrogate).filter(Surrogate.id == submission.surrogate_id).first()
        if surrogate and surrogate_updates:
            from app.services import surrogate_service

            surrogate_update = SurrogateUpdate(**surrogate_updates)
            surrogate_service.update_surrogate(
                db=db,
                surrogate=surrogate,
                data=surrogate_update,
                user_id=user_id,
                org_id=submission.organization_id,
                commit=False,
            )
        if surrogate:
            _apply_medical_values(db, submission, surrogate, user_id, medical_values)

    from app.services import activity_service

    if submission.surrogate_id:
        activity_service.log_activity(
            db=db,
            surrogate_id=submission.surrogate_id,
            organization_id=submission.organization_id,
            activity_type=SurrogateActivityType.APPLICATION_EDITED,
            actor_user_id=user_id,
            details={
                "changes": {k: {"old": old_values.get(k), "new": v} for k, v in new_values.items()},
                "surrogate_updates": updated_surrogate_fields,
            },
        )

    db.commit()
    db.refresh(submission)
    return old_values, updated_surrogate_fields


def _validate_answers(schema: FormSchema, answers: dict[str, Any]) -> None:
    if not isinstance(answers, dict):
        raise ValueError("Answers must be an object")
    fields = flatten_fields(schema)
    for key, field in fields.items():
        if not _is_field_visible(field, answers, fields):
            continue
        value = answers.get(key)
        if field.type == "file":
            continue
        if field.required and (value is None or value == "" or value == []):
            raise ValueError(f"Missing required field: {field.label}")
        if value is None or value == "":
            continue
        _validate_field_value(field, value)


def _validate_field_value(field: FormField, value: Any) -> None:
    field_type = field.type
    if field_type in {"text", "textarea", "email", "phone", "address"}:
        if not isinstance(value, str):
            raise ValueError(f"Field '{field.label}' must be a string")
        if field_type == "email":
            try:
                # Not pydantic's EmailStr: it also accepts "Name <address>", and the answer is
                # stored as typed.
                validate_email(value.strip(), check_deliverability=False)
            except Exception as exc:
                raise ValueError(f"Field '{field.label}' must be a valid email address") from exc
        if field_type == "phone":
            try:
                normalize_phone(value)
            except ValueError as exc:
                raise ValueError(f"Field '{field.label}' must be a valid phone number") from exc
        validation = field.validation
        if validation:
            if validation.min_length is not None and len(value) < validation.min_length:
                raise ValueError(
                    f"Field '{field.label}' must be at least {validation.min_length} characters"
                )
            if validation.max_length is not None and len(value) > validation.max_length:
                raise ValueError(
                    f"Field '{field.label}' must be at most {validation.max_length} characters"
                )
            if validation.pattern:
                try:
                    if re.fullmatch(validation.pattern, value) is None:
                        raise ValueError(f"Field '{field.label}' does not match required pattern")
                except re.error as exc:
                    raise ValueError(f"Invalid validation pattern for '{field.label}'") from exc
        return

    if field_type == "number":
        numeric_value: float | None = None
        if isinstance(value, (int, float)):
            numeric_value = float(value)
        elif isinstance(value, str):
            try:
                numeric_value = float(value)
            except ValueError:
                pass
        if numeric_value is None:
            raise ValueError(f"Field '{field.label}' must be a number")
        validation = field.validation
        if validation:
            if validation.min_value is not None and numeric_value < validation.min_value:
                raise ValueError(f"Field '{field.label}' must be at least {validation.min_value}")
            if validation.max_value is not None and numeric_value > validation.max_value:
                raise ValueError(f"Field '{field.label}' must be at most {validation.max_value}")
        return

    if field_type == "height":
        if isinstance(value, (int, float)):
            numeric_value = float(value)
        elif isinstance(value, str):
            transformed = transform_height_flexible(value)
            if not transformed.success or transformed.value is None:
                raise ValueError(f"Field '{field.label}' must be a valid height")
            numeric_value = float(transformed.value)
        else:
            raise ValueError(f"Field '{field.label}' must be a valid height")

        if numeric_value < 0:
            raise ValueError(f"Field '{field.label}' must be a valid height")
        return

    if field_type == "date":
        if isinstance(value, date):
            return
        if isinstance(value, str):
            try:
                date.fromisoformat(value)
                return
            except ValueError:
                pass
        raise ValueError(f"Field '{field.label}' must be a date (YYYY-MM-DD)")

    if field_type in {"select", "radio"}:
        if not isinstance(value, str):
            raise ValueError(f"Field '{field.label}' must be a string")
        if field.options:
            allowed = {o.value for o in field.options}
            if value not in allowed:
                raise ValueError(f"Invalid option for '{field.label}'")
        return

    if field_type == "multiselect":
        if not isinstance(value, list):
            raise ValueError(f"Field '{field.label}' must be a list")
        for item in value:
            if not isinstance(item, str):
                raise ValueError(f"Field '{field.label}' must be a list of strings")
        if field.options:
            allowed = {o.value for o in field.options}
            for item in value:
                if item not in allowed:
                    raise ValueError(f"Invalid option for '{field.label}'")
        return

    if field_type == "checkbox":
        # Checkbox fields with options behave like a multiselect. Without options, treat as a boolean.
        if field.options:
            if not isinstance(value, list):
                raise ValueError(f"Field '{field.label}' must be a list")
            for item in value:
                if not isinstance(item, str):
                    raise ValueError(f"Field '{field.label}' must be a list of strings")
            allowed = {o.value for o in field.options}
            for item in value:
                if item not in allowed:
                    raise ValueError(f"Invalid option for '{field.label}'")
            return

        if not isinstance(value, bool):
            raise ValueError(f"Field '{field.label}' must be a boolean")
        return

    if field_type == "file":
        return

    if field_type == "repeatable_table":
        _validate_repeatable_table(field, value)
        return

    if field_type == "table":
        _validate_fixed_table(field, value)
        return

    raise ValueError(f"Unsupported field type: {field_type}")


def _validate_repeatable_table(field: FormField, value: Any) -> None:
    if not isinstance(value, list):
        raise ValueError(f"Field '{field.label}' must be a list")
    columns = field.columns or []
    if not columns:
        raise ValueError(f"Field '{field.label}' must define columns")
    min_rows = field.min_rows
    max_rows = field.max_rows
    if min_rows is not None and len(value) < min_rows:
        raise ValueError(f"Field '{field.label}' requires at least {min_rows} rows")
    if max_rows is not None and len(value) > max_rows:
        raise ValueError(f"Field '{field.label}' allows at most {max_rows} rows")

    for row in value:
        if not isinstance(row, dict):
            raise ValueError(f"Field '{field.label}' rows must be objects")
        for column in columns:
            column_value = row.get(column.key)
            if column.required and (column_value is None or column_value == ""):
                raise ValueError(f"Missing required value: {column.label}")
            if column_value is None or column_value == "":
                continue
            _validate_table_column_value(field.label, column, column_value)


def _validate_fixed_table(field: FormField, value: Any) -> None:
    if not isinstance(value, list):
        raise ValueError(f"Field '{field.label}' must be a list")

    columns = field.columns or []
    if not columns:
        raise ValueError(f"Field '{field.label}' must define columns")

    rows = field.rows or []
    if not rows:
        raise ValueError(f"Field '{field.label}' must define rows")

    row_map: dict[str, dict[str, Any]] = {}
    for row in value:
        if not isinstance(row, dict):
            raise ValueError(f"Field '{field.label}' rows must be objects")
        row_key = row.get("row_key")
        if not isinstance(row_key, str) or not row_key:
            raise ValueError(f"Field '{field.label}' rows must include row_key")
        row_map[row_key] = row

    expected_row_keys = {row.key for row in rows}
    unexpected_row_keys = set(row_map) - expected_row_keys
    if unexpected_row_keys:
        raise ValueError(f"Field '{field.label}' includes unexpected rows")

    for row in rows:
        submitted_row = row_map.get(row.key)
        if submitted_row is None:
            raise ValueError(f"Missing required row: {row.label}")

        for column in columns:
            column_value = submitted_row.get(column.key)
            if column.required and (column_value is None or column_value == ""):
                raise ValueError(f"Missing required value: {row.label} / {column.label}")
            if column_value is None or column_value == "":
                continue
            _validate_table_column_value(field.label, column, column_value)


def _validate_table_column_value(field_label: str, column: FormFieldColumn, value: Any) -> None:
    column_type = column.type
    if column_type in {"text", "textarea"}:
        if not isinstance(value, str):
            raise ValueError(f"Column '{column.label}' must be a string")
        return

    if column_type == "number":
        if isinstance(value, (int, float)):
            return
        if isinstance(value, str):
            try:
                float(value)
                return
            except ValueError:
                pass
        raise ValueError(f"Column '{column.label}' must be a number")

    if column_type == "date":
        if isinstance(value, date):
            return
        if isinstance(value, str):
            try:
                date.fromisoformat(value)
                return
            except ValueError:
                pass
        raise ValueError(f"Column '{column.label}' must be a date (YYYY-MM-DD)")

    if column_type in {"select", "radio"}:
        if not isinstance(value, str):
            raise ValueError(f"Column '{column.label}' must be a string")
        if column.options:
            allowed = {o.value for o in column.options}
            if value not in allowed:
                raise ValueError(f"Invalid option for '{column.label}'")
        return

    raise ValueError(f"Unsupported column type: {column_type}")


def _is_field_visible(
    field: FormField, answers: dict[str, Any], fields: dict[str, FormField]
) -> bool:
    condition = field.show_if
    if not condition:
        return True
    target_field = fields.get(condition.field_key)
    if not target_field:
        return True
    return _evaluate_condition(condition, answers.get(condition.field_key))


def _evaluate_condition(condition: FormFieldCondition, value: Any) -> bool:
    operator = condition.operator
    expected = condition.value

    if operator == "is_empty":
        return value is None or value == "" or value == []
    if operator == "is_not_empty":
        return not (value is None or value == "" or value == [])

    if operator == "equals":
        if expected is not None and isinstance(expected, str) and value is not None:
            return str(value) == expected
        return value == expected
    if operator == "not_equals":
        if expected is not None and isinstance(expected, str) and value is not None:
            return str(value) != expected
        return value != expected
    if operator == "contains":
        if isinstance(value, list):
            return expected in value if expected is not None else False
        if isinstance(value, str) and isinstance(expected, str):
            return expected in value
        return False
    if operator == "not_contains":
        if isinstance(value, list):
            return expected not in value if expected is not None else True
        if isinstance(value, str) and isinstance(expected, str):
            return expected not in value
        return True

    return True


def _validate_files(form: Form, files: list[UploadFile]) -> list[str]:
    if not files:
        return []
    max_count = form.max_file_count if form.max_file_count is not None else DEFAULT_MAX_FILE_COUNT
    if len(files) > max_count:
        raise ValueError(f"Maximum {max_count} files allowed")

    validated: list[str] = []
    for file in files:
        validated.append(_validate_file(form, file))
    return validated


_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_JPEG_SIGNATURE_PREFIX = b"\xff\xd8\xff"
_OLE_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_ZIP_SIGNATURE_PREFIXES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
_EXECUTABLE_SIGNATURE_PREFIXES = (
    b"MZ",  # Windows PE
    b"\x7fELF",  # Linux ELF
    b"\xfe\xed\xfa\xce",  # Mach-O (32-bit)
    b"\xfe\xed\xfa\xcf",  # Mach-O (64-bit)
    b"\xcf\xfa\xed\xfe",  # Mach-O (reverse endian)
    b"\xca\xfe\xba\xbe",  # Mach-O fat
    b"\xbe\xba\xfe\xca",  # Mach-O fat (reverse endian)
)


def _read_file_prefix(file: UploadFile, size: int) -> bytes:
    """Read bytes from the beginning of the upload without consuming the stream."""
    try:
        file.file.seek(0)
        return file.file.read(size)
    finally:
        file.file.seek(0)


def _zip_contains(file: UploadFile, name: str) -> bool:
    try:
        file.file.seek(0)
        with zipfile.ZipFile(file.file) as zf:
            try:
                zf.getinfo(name)
                return True
            except KeyError:
                return False
    except zipfile.BadZipFile:
        return False
    finally:
        file.file.seek(0)


def _is_probably_text(data: bytes) -> bool:
    if not data:
        return True
    if b"\x00" in data:
        return False
    # Reject a high concentration of control characters (common binary heuristic).
    bad = 0
    for b in data:
        if b in (9, 10, 13):  # \t, \n, \r
            continue
        if b < 32 or b == 127:
            bad += 1
    return (bad / len(data)) <= 0.05


def _sniff_video_kind(file: UploadFile) -> str | None:
    head = _read_file_prefix(file, 16)
    if len(head) < 12:
        return None
    if head[4:8] != b"ftyp":
        return None
    major_brand = head[8:12]
    return "mov" if major_brand == b"qt  " else "mp4"


def _extension_mime_candidates(ext: str) -> tuple[str, ...]:
    built_in = _FORM_UPLOAD_EXTENSION_TO_MIME_TYPES.get(ext)
    if built_in:
        return built_in

    guessed, _ = mimetypes.guess_type(f"upload.{ext}")
    if not guessed:
        return ()
    normalized = _MIME_TYPE_ALIASES.get(guessed.lower(), guessed.lower())
    return (normalized,)


def _validate_extension_signature(ext: str, head: bytes, file: UploadFile) -> None:
    # Verify the actual file bytes match the extension (do NOT trust multipart Content-Type).
    if ext == "pdf":
        stripped = head.lstrip(b"\xef\xbb\xbf \t\r\n")
        if not stripped.startswith(b"%PDF-"):
            raise ValueError("File content does not match .pdf")
        return
    if ext == "png":
        if not head.startswith(_PNG_SIGNATURE):
            raise ValueError("File content does not match .png")
        return
    if ext in ("jpg", "jpeg"):
        if not head.startswith(_JPEG_SIGNATURE_PREFIX):
            raise ValueError("File content does not match .jpg/.jpeg")
        return
    if ext in ("doc", "xls"):
        if not head.startswith(_OLE_SIGNATURE):
            raise ValueError("File content does not match .doc/.xls")
        return
    if ext in ("docx", "xlsx"):
        if not head.startswith(_ZIP_SIGNATURE_PREFIXES):
            raise ValueError("File content does not match .docx/.xlsx")
        if not _zip_contains(file, "[Content_Types].xml"):
            raise ValueError("File content does not match .docx/.xlsx")
        if ext == "docx" and not _zip_contains(file, "word/document.xml"):
            raise ValueError("File content does not match .docx")
        if ext == "xlsx" and not _zip_contains(file, "xl/workbook.xml"):
            raise ValueError("File content does not match .xlsx")
        return
    if ext == "csv":
        sample = _read_file_prefix(file, 4096)
        if not _is_probably_text(sample):
            raise ValueError("File content does not match .csv")
        return
    if ext in ("mp4", "mov"):
        kind = _sniff_video_kind(file)
        if kind != ext:
            raise ValueError("File content does not match video type")
        return


def _validate_custom_extension_content(
    ext: str,
    candidates: tuple[str, ...],
    file: UploadFile,
) -> None:
    # For text-like custom types, reject binary payloads.
    # For other custom types, rely on extension policy + executable signature guard.
    is_text_like = any(
        mime.startswith("text/") or mime in _CUSTOM_TEXT_LIKE_MIME_TYPES for mime in candidates
    )
    if is_text_like:
        sample = _read_file_prefix(file, 4096)
        if not _is_probably_text(sample):
            raise ValueError(f"File content does not match .{ext}")


def _validate_file(form: Form, file: UploadFile) -> str:
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    max_size = (
        form.max_file_size_bytes
        if form.max_file_size_bytes is not None
        else DEFAULT_MAX_FILE_SIZE_BYTES
    )
    if file_size > max_size:
        max_mb = max_size / (1024 * 1024)
        raise ValueError(f"File size exceeds {max_mb:.0f} MB limit")

    if not file.filename:
        raise ValueError("Filename is required")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext in BLOCKED_EXTENSIONS:
        raise ValueError(f"File extension '.{ext}' not allowed")
    if not ext:
        raise ValueError("File type not allowed")

    # Determine allowed MIME patterns for the form. If unset/empty, use a safe default.
    allowed_patterns: list[str] = []
    for item in form.allowed_mime_types or []:
        if not isinstance(item, str):
            continue
        cleaned = item.strip().lower()
        if not cleaned:
            continue
        allowed_patterns.append(_MIME_TYPE_ALIASES.get(cleaned, cleaned))
    if not allowed_patterns:
        allowed_patterns = DEFAULT_ALLOWED_FORM_UPLOAD_MIME_TYPES

    head = _read_file_prefix(file, 512)
    if head.startswith(_EXECUTABLE_SIGNATURE_PREFIXES):
        raise ValueError("Executable files are not allowed")

    candidates = _extension_mime_candidates(ext)
    if not candidates:
        raise ValueError("File type not allowed")

    if ext in _FORM_UPLOAD_EXTENSION_TO_MIME_TYPES:
        _validate_extension_signature(ext, head, file)
    else:
        _validate_custom_extension_content(ext, candidates, file)

    # Choose a canonical MIME type for storage/auditing based on the extension, but only
    # if it is allowed by the form's configured allowed_mime_types.
    for mime in candidates:
        if _mime_allowed(mime, allowed_patterns):
            return mime
    raise ValueError("File type not allowed")


def _mime_allowed(content_type: str, allowed: list[str]) -> bool:
    for item in allowed:
        item = item.strip()
        if not item:
            continue
        if item.endswith("/*"):
            prefix = item[:-1]
            if content_type.startswith(prefix):
                return True
        if content_type == item:
            return True
    return False


def _store_submission_file(
    db: Session,
    submission: FormSubmission,
    file: UploadFile,
    form: Form,
    field_key: str | None,
    content_type: str | None = None,
) -> FormSubmissionFile:
    # Prefer a validated content type from the caller. Fall back to UploadFile.content_type.
    # (We still verify content in `_validate_file` for public upload flows.)
    resolved_content_type = (
        content_type or file.content_type or ""
    ).strip() or "application/octet-stream"
    # Strip charset, etc.
    resolved_content_type = (
        resolved_content_type.split(";", 1)[0].strip() or "application/octet-stream"
    )

    scan_enabled = getattr(settings, "ATTACHMENT_SCAN_ENABLED", False)
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)

    processed_file = sanitize_upload_content(
        file.filename or "upload", resolved_content_type, file.file
    )
    checksum = calculate_checksum(processed_file)
    ext = file.filename.rsplit(".", 1)[-1].lower() if file.filename else ""
    suffix = f".{ext}" if ext else ""
    storage_key = (
        f"{submission.organization_id}/form-submissions/{submission.id}/{uuid.uuid4()}{suffix}"
    )

    store_file(storage_key, processed_file, resolved_content_type)
    register_storage_cleanup_on_rollback(db, storage_key)

    record = FormSubmissionFile(
        organization_id=submission.organization_id,
        submission_id=submission.id,
        filename=file.filename or "upload",
        field_key=field_key,
        storage_key=storage_key,
        content_type=resolved_content_type,
        file_size=file_size,
        checksum_sha256=checksum,
        scan_status="pending" if scan_enabled else "clean",
        quarantined=False,
    )
    db.add(record)
    db.flush()

    if scan_enabled:
        ensure_submission_file_scan_job(
            db=db,
            org_id=submission.organization_id,
            submission_file_id=record.id,
            commit=False,
        )
    return record


def build_surrogate_updates_for_submission(
    db: Session,
    submission: FormSubmission,
    *,
    strict: bool = True,
) -> dict[str, Any]:
    mappings = _get_submission_mappings(db, submission)
    return _build_surrogate_updates(submission, mappings, strict=strict)


def _build_surrogate_updates(
    submission: FormSubmission,
    mappings: list[dict[str, str]],
    *,
    strict: bool = True,
) -> dict[str, Any]:
    updates: dict[str, Any] = {}
    for mapping in mappings:
        field_key = mapping.get("field_key")
        surrogate_field = mapping.get("surrogate_field")
        if not field_key or not surrogate_field:
            continue
        if surrogate_field not in FORM_SURROGATE_FIELD_TYPES:
            continue
        value = submission.answers_json.get(field_key)
        if value in (None, ""):
            continue
        try:
            updates[surrogate_field] = coerce_surrogate_field_value(surrogate_field, value)
        except ValueError:
            if strict:
                raise
            logger.info(
                "Skipping invalid mapped form field %s on submission %s during lead promotion",
                surrogate_field,
                submission.id,
            )
    return updates


def _apply_medical_values(
    db: Session,
    submission: FormSubmission,
    surrogate: Surrogate,
    user_id: uuid.UUID | None,
    medical_values: dict[str, dict[str, Any]],
) -> None:
    """Apply mapped medical answers to the surrogate's current medical records."""
    if not medical_values:
        return
    medical_record_service.apply_form_values(
        db,
        medical_record_service.RecordOwner.for_surrogate(surrogate),
        user_id,
        medical_values,
        medical_record_service.org_local_date(
            db, submission.organization_id, submission.submitted_at
        ),
    )


def _snapshot_mappings(db: Session, form_id: uuid.UUID) -> list[dict[str, str]]:
    return [
        {"field_key": mapping.field_key, "surrogate_field": mapping.surrogate_field}
        for mapping in list_field_mappings(db, form_id)
    ]


def _get_submission_mappings(db: Session, submission: FormSubmission) -> list[dict[str, str]]:
    if submission.mapping_snapshot is not None:
        return submission.mapping_snapshot
    return _snapshot_mappings(db, submission.form_id)


def _get_file_fields(
    schema: FormSchema, answers: dict[str, Any] | None = None
) -> dict[str, FormField]:
    fields: dict[str, FormField] = {}
    field_map = flatten_fields(schema)
    for page in schema.pages:
        for field in page.fields:
            if field.type == "file":
                if answers is not None and not _is_field_visible(field, answers, field_map):
                    continue
                fields[field.key] = field
    return fields


def _resolve_file_field_keys(
    file_fields: dict[str, FormField],
    files: list[UploadFile],
    file_field_keys: list[str] | None,
) -> list[str]:
    if not files:
        if file_field_keys:
            raise ValueError("file_field_keys provided without files")
        return []

    if not file_fields:
        raise ValueError("Form does not accept file uploads")

    provided_keys = file_field_keys or []
    field_keys = list(file_fields.keys())

    if len(file_fields) == 1:
        only_key = field_keys[0]
        if provided_keys:
            if len(provided_keys) != len(files):
                raise ValueError("file_field_keys length must match files")
            for key in provided_keys:
                if key != only_key:
                    raise ValueError(f"Unknown file field: {key}")
            return provided_keys
        return [only_key for _ in files]

    if not provided_keys:
        if len(files) == 1:
            # Gracefully map a single upload to the first configured file field.
            return [field_keys[0]]
        raise ValueError("file_field_keys required when multiple file fields are configured")
    if len(provided_keys) != len(files):
        raise ValueError("file_field_keys length must match files")
    for key in provided_keys:
        if key not in file_fields:
            raise ValueError(f"Unknown file field: {key}")
    return provided_keys


def _validate_required_file_fields(
    file_fields: dict[str, FormField], file_field_keys: list[str]
) -> None:
    required_keys = {key for key, field in file_fields.items() if field.required}
    if not required_keys:
        return
    provided = set(file_field_keys)
    missing = required_keys - provided
    if missing:
        missing_key = next(iter(missing))
        label = file_fields[missing_key].label or missing_key
        raise ValueError(f"Missing required file: {label}")


def _validate_file_field_limits(
    file_fields: dict[str, FormField], file_field_keys: list[str]
) -> None:
    if not file_field_keys:
        return

    counts: dict[str, int] = {}
    for key in file_field_keys:
        counts[key] = counts.get(key, 0) + 1
        if counts[key] > PER_FILE_FIELD_MAX_COUNT:
            label = file_fields[key].label if key in file_fields else None
            label_text = label or key
            raise ValueError(f"Maximum {PER_FILE_FIELD_MAX_COUNT} files allowed for {label_text}")


def _coerce_surrogate_value(surrogate_field: str, value: Any) -> Any:
    return coerce_surrogate_field_value(surrogate_field, value)
