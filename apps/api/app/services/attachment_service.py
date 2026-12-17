"""Attachment service for file uploads with security features."""

import csv
import hashlib
import logging
import os
import shutil
import tempfile
import uuid
from datetime import UTC, datetime, timedelta
from io import BytesIO, StringIO
from typing import BinaryIO

from botocore.client import BaseClient
from botocore.exceptions import ClientError
from sqlalchemy import event
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.safe_errors import exception_summary, safe_error_text
from app.db.enums import AuditEventType, JobStatus, JobType
from app.db.models import Attachment, Donor, Job
from app.services import audit_service, job_service, storage_client

logger = logging.getLogger(__name__)


def _record_shared_entity_activity(
    db: Session,
    attachment: Attachment,
    activity_type: str,
    actor_user_id: uuid.UUID | None,
    *,
    occurred_at: datetime | None = None,
) -> None:
    entity_type = (
        "donor"
        if attachment.donor_id
        else "intended_parent"
        if attachment.intended_parent_id
        else None
    )
    entity_id = attachment.donor_id or attachment.intended_parent_id
    if entity_type is None or entity_id is None:
        return
    from app.services import entity_activity_service

    entity_activity_service.record_activity(
        db,
        org_id=attachment.organization_id,
        entity_type=entity_type,
        entity_id=entity_id,
        activity_type=activity_type,
        actor_user_id=actor_user_id,
        details={"attachment_id": str(attachment.id)},
        occurred_at=occurred_at,
    )


class AttachmentStorageError(RuntimeError):
    """Raised when attachment storage fails."""


# =============================================================================
# Configuration
# =============================================================================

ALLOWED_EXTENSIONS = {
    "pdf",
    "png",
    "jpg",
    "jpeg",
    "doc",
    "docx",
    "xls",
    "xlsx",
    "csv",
    "mp4",
    "mov",
}
ALLOWED_MIME_TYPES = {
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
}
EXTENSION_TO_MIME_TYPES: dict[str, tuple[str, ...]] = {
    "pdf": ("application/pdf",),
    "png": ("image/png",),
    "jpg": ("image/jpeg",),
    "jpeg": ("image/jpeg",),
    "doc": ("application/msword",),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document",),
    "xls": ("application/vnd.ms-excel",),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",),
    "csv": ("text/csv", "application/csv", "application/vnd.ms-excel"),
    "mp4": ("video/mp4",),
    "mov": ("video/quicktime",),
}
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB
SIGNED_URL_EXPIRY_SECONDS = 300  # 5 minutes

_EXECUTABLE_SIGNATURE_PREFIXES = (
    b"MZ",  # Windows PE
    b"\x7fELF",  # Linux ELF
    b"\xfe\xed\xfa\xce",  # Mach-O (32-bit)
    b"\xfe\xed\xfa\xcf",  # Mach-O (64-bit)
    b"\xcf\xfa\xed\xfe",  # Mach-O (reverse endian)
    b"\xca\xfe\xba\xbe",  # Mach-O fat
    b"\xbe\xba\xfe\xca",  # Mach-O fat (reverse endian)
)
_CSV_MIME_TYPES = {"text/csv", "application/csv", "application/vnd.ms-excel"}
_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@")


# =============================================================================
# Storage Backend
# =============================================================================


def _get_s3_client() -> BaseClient:
    """Get boto3 S3 client."""
    return storage_client.get_s3_client()


def _get_storage_backend() -> str:
    """Get configured storage backend."""
    return getattr(settings, "STORAGE_BACKEND", "local")


def _get_local_storage_path() -> str:
    """Get local storage directory path."""
    path = getattr(settings, "LOCAL_STORAGE_PATH", None)
    if not path:
        path = os.path.join(tempfile.gettempdir(), "crm-attachments")
    os.makedirs(path, exist_ok=True)
    return path


def resolve_local_storage_path(storage_key: str) -> str:
    """Resolve a local storage key while enforcing the storage root boundary."""
    base_dir = os.path.abspath(_get_local_storage_path())
    resolved_path = os.path.abspath(os.path.join(base_dir, storage_key))
    try:
        is_within_base = os.path.commonpath([resolved_path, base_dir]) == base_dir
    except ValueError:
        is_within_base = False
    if not is_within_base:
        raise ValueError("Invalid local storage path")
    return resolved_path


# =============================================================================
# File Operations
# =============================================================================


def calculate_checksum(file: BinaryIO) -> str:
    """Calculate SHA-256 checksum of file."""
    sha256 = hashlib.sha256()
    file.seek(0)
    for chunk in iter(lambda: file.read(8192), b""):
        sha256.update(chunk)
    file.seek(0)
    return sha256.hexdigest()


def _read_file_prefix(file: BinaryIO, size: int) -> bytes:
    """Read bytes from the beginning of a file without consuming the stream."""
    pos = file.tell()
    try:
        file.seek(0)
        return file.read(size)
    finally:
        file.seek(pos)


def _normalize_content_type(content_type: str | None) -> str:
    raw = (content_type or "").strip()
    if not raw:
        return "application/octet-stream"
    return raw.split(";", 1)[0].strip().lower() or "application/octet-stream"


def _sanitize_csv_cell(value: str) -> str:
    if value and value[0] in _CSV_FORMULA_PREFIXES:
        return f"'{value}"
    return value


def sanitize_csv(file: BinaryIO) -> BinaryIO:
    """Escape dangerous spreadsheet formulas in CSV uploads."""
    try:
        file.seek(0)
        decoded = file.read().decode("utf-8-sig")
        reader = csv.reader(StringIO(decoded, newline=""), strict=True)
        output = StringIO(newline="")
        writer = csv.writer(output, lineterminator="\r\n")
        for row in reader:
            writer.writerow([_sanitize_csv_cell(cell) for cell in row])
    except (UnicodeDecodeError, csv.Error) as exc:
        raise ValueError("Invalid CSV file") from exc

    sanitized = BytesIO(output.getvalue().encode("utf-8"))
    sanitized.seek(0)
    return sanitized


def sanitize_upload_content(filename: str, content_type: str, file: BinaryIO) -> BinaryIO:
    """Apply content-specific sanitization before storage."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    normalized_content_type = _normalize_content_type(content_type)
    if ext == "csv" or normalized_content_type in _CSV_MIME_TYPES:
        return sanitize_csv(file)
    return strip_exif_data(file, normalized_content_type)


def validate_file(
    filename: str,
    content_type: str,
    file_size: int,
    allowed_extensions: set[str] | None = None,
    allowed_mime_types: set[str] | None = None,
) -> tuple[bool, str | None]:
    """
    Validate file against allowlists and size limits.

    Returns (is_valid, error_message)
    """
    # Check extension
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    allowed_exts = allowed_extensions or ALLOWED_EXTENSIONS
    allowed_mimes = allowed_mime_types or ALLOWED_MIME_TYPES
    normalized_content_type = _normalize_content_type(content_type)

    if ext not in allowed_exts:
        return False, f"File extension '.{ext}' not allowed"

    # Check MIME type
    if normalized_content_type not in allowed_mimes:
        return False, f"Content type '{normalized_content_type}' not allowed"

    # Enforce extension/MIME consistency for known file types.
    # Custom extension allowlists can still opt-in for additional types not mapped here.
    expected_mimes = EXTENSION_TO_MIME_TYPES.get(ext)
    if expected_mimes and normalized_content_type not in expected_mimes:
        expected = ", ".join(expected_mimes)
        return (
            False,
            f"Content type '{normalized_content_type}' does not match extension '.{ext}' "
            f"(expected: {expected})",
        )

    # Check size
    if file_size > MAX_FILE_SIZE_BYTES:
        max_mb = MAX_FILE_SIZE_BYTES / (1024 * 1024)
        return False, f"File size exceeds {max_mb:.0f} MB limit"

    return True, None


def store_file(storage_key: str, file: BinaryIO, content_type: str) -> None:
    """Store file to configured backend."""
    backend = _get_storage_backend()

    if backend == "s3":
        # Use static payload uploads to avoid multipart/chunked signature issues
        # on some S3-compatible endpoints (for example GCS XML API).
        file.seek(0)
        payload = file.read()
        _store_s3_object_with_signature_retry(
            storage_key=storage_key,
            payload=payload,
            content_type=_normalize_content_type(content_type),
        )
    else:
        # Local storage
        path = resolve_local_storage_path(storage_key)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            file.seek(0)
            shutil.copyfileobj(file, f)


def _put_s3_object(
    client: BaseClient,
    *,
    bucket: str,
    storage_key: str,
    payload: bytes,
    content_type: str,
) -> None:
    client.put_object(
        Bucket=bucket,
        Key=storage_key,
        Body=payload,
        ContentLength=len(payload),
        ContentType=content_type,
    )


def _store_s3_object_with_signature_retry(
    *,
    storage_key: str,
    payload: bytes,
    content_type: str,
) -> None:
    bucket = getattr(settings, "S3_BUCKET", "crm-attachments")

    try:
        _put_s3_object(
            _get_s3_client(),
            bucket=bucket,
            storage_key=storage_key,
            payload=payload,
            content_type=content_type,
        )
        return
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code != "SignatureDoesNotMatch":
            raise
        logger.warning(
            "Attachment upload failed with SignatureDoesNotMatch; retrying with region=auto"
        )

    try:
        _put_s3_object(
            storage_client.get_s3_client(region="auto"),
            bucket=bucket,
            storage_key=storage_key,
            payload=payload,
            content_type=content_type,
        )
        return
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code != "SignatureDoesNotMatch":
            raise
        logger.warning(
            "Attachment upload still failed with region=auto; retrying with signature_version=s3"
        )

    _put_s3_object(
        storage_client.get_s3_client(region="auto", signature_version="s3"),
        bucket=bucket,
        storage_key=storage_key,
        payload=payload,
        content_type=content_type,
    )


def strip_exif_data(file: BinaryIO, content_type: str) -> BinaryIO:
    """
    Strip EXIF metadata from image files for privacy.

    Returns the same file object if not an image.
    Raises ValueError when image processing fails to ensure uploads fail closed.
    """
    if content_type not in ("image/jpeg", "image/png"):
        return file

    try:
        from io import BytesIO

        from PIL import Image, UnidentifiedImageError

        file.seek(0)
        img = Image.open(file)
        img.load()

        img_format = "JPEG" if content_type == "image/jpeg" else "PNG"
        # JPEG does not support alpha/palette modes; normalize to RGB before encoding.
        if img_format == "JPEG" and img.mode not in {"RGB", "L", "CMYK", "YCbCr"}:
            img = img.convert("RGB")

        # Save to new buffer
        output = BytesIO()
        if img_format == "JPEG":
            img.save(output, format=img_format, quality=95)
        else:
            img.save(output, format=img_format)
        output.seek(0)

        return output

    except ImportError as exc:
        raise ValueError("Image processing is unavailable") from exc
    except UnidentifiedImageError as exc:
        raise ValueError("Invalid image file") from exc
    except Exception as exc:
        raise ValueError("Failed to sanitize image file") from exc


def generate_signed_url(storage_key: str, expires_in_seconds: int | None = None) -> str:
    """Generate signed download URL."""
    backend = _get_storage_backend()
    expires_in = expires_in_seconds or SIGNED_URL_EXPIRY_SECONDS

    if backend == "s3":
        s3 = _get_s3_client()
        bucket = getattr(settings, "S3_BUCKET", "crm-attachments")
        try:
            url = s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": storage_key},
                ExpiresIn=expires_in,
            )
            return url
        except ClientError:
            return ""
    else:
        # Local: return file path (for dev only)
        return f"/attachments/local/{storage_key}"


def load_file_bytes(storage_key: str) -> bytes:
    """Load raw file bytes from the configured storage backend."""
    backend = _get_storage_backend()

    if backend == "s3":
        s3 = _get_s3_client()
        bucket = getattr(settings, "S3_BUCKET", "crm-attachments")
        response = s3.get_object(Bucket=bucket, Key=storage_key)
        body = response.get("Body")
        if body is None:
            raise FileNotFoundError(f"Attachment storage object missing: {storage_key}")
        return body.read()

    path = resolve_local_storage_path(storage_key)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Attachment storage object missing: {storage_key}")
    with open(path, "rb") as f:
        return f.read()


def delete_file(storage_key: str) -> None:
    """Delete file from storage (for permanent deletion)."""
    backend = _get_storage_backend()

    if backend == "s3":
        s3 = _get_s3_client()
        bucket = getattr(settings, "S3_BUCKET", "crm-attachments")
        s3.delete_object(Bucket=bucket, Key=storage_key)
    else:
        path = resolve_local_storage_path(storage_key)
        if os.path.exists(path):
            os.remove(path)


def _cleanup_storage_keys(session: Session, delete_files: bool) -> None:
    keys = session.info.pop("storage_cleanup_keys", set())
    session.info.pop("storage_cleanup_listener", None)
    if not delete_files:
        return
    for key in keys:
        try:
            delete_file(key)
        except Exception as exc:
            logger.debug("Failed to delete storage key %s: %s", key, exc, exc_info=exc)


def _after_commit_cleanup(session: Session) -> None:
    _cleanup_storage_keys(session, delete_files=False)


def _after_rollback_cleanup(session: Session) -> None:
    _cleanup_storage_keys(session, delete_files=True)


def register_storage_cleanup_on_rollback(db: Session, storage_key: str) -> None:
    """Delete stored files if the enclosing transaction rolls back."""
    keys = db.info.setdefault("storage_cleanup_keys", set())
    keys.add(storage_key)
    if db.info.get("storage_cleanup_listener"):
        return
    db.info["storage_cleanup_listener"] = True
    event.listen(db, "after_commit", _after_commit_cleanup, once=True)
    event.listen(db, "after_rollback", _after_rollback_cleanup, once=True)


# =============================================================================
# Service Functions
# =============================================================================


def upload_attachment(
    db: Session,
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    filename: str,
    content_type: str,
    file: BinaryIO,
    file_size: int,
    surrogate_id: uuid.UUID | None = None,
    intended_parent_id: uuid.UUID | None = None,
    donor_id: uuid.UUID | None = None,
    allowed_extensions: set[str] | None = None,
    allowed_mime_types: set[str] | None = None,
    match_id: uuid.UUID | None = None,
    attempt_id: uuid.UUID | None = None,
) -> Attachment:
    """
    Upload and store an attachment.

    File is scanned asynchronously; only infected/failed scans are quarantined.
    A surrogate, intended parent, or donor may own the attachment.
    """
    # Validate
    is_valid, error = validate_file(
        filename,
        content_type,
        file_size,
        allowed_extensions=allowed_extensions,
        allowed_mime_types=allowed_mime_types,
    )
    if not is_valid:
        raise ValueError(error)
    normalized_content_type = _normalize_content_type(content_type)

    scan_enabled = getattr(settings, "ATTACHMENT_SCAN_ENABLED", False)

    head = _read_file_prefix(file, 8)
    if head.startswith(_EXECUTABLE_SIGNATURE_PREFIXES):
        raise ValueError("Executable files are not allowed")

    processed_file = sanitize_upload_content(filename, normalized_content_type, file)

    # Calculate checksum
    checksum = calculate_checksum(processed_file)

    # Generate storage key
    attachment_id = uuid.uuid4()
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    entity_id = surrogate_id or intended_parent_id or donor_id or match_id
    storage_key = f"{org_id}/{entity_id}/{attachment_id}.{ext}"

    # Store file
    try:
        store_file(storage_key, processed_file, normalized_content_type)
    except Exception as exc:  # noqa: BLE001 - surface a clean error to callers
        logger.exception("Failed to store attachment for key %s", storage_key)
        raise AttachmentStorageError("Failed to store attachment. Please try again.") from exc
    register_storage_cleanup_on_rollback(db, storage_key)

    # Create record
    attachment = Attachment(
        id=attachment_id,
        organization_id=org_id,
        surrogate_id=surrogate_id,
        intended_parent_id=intended_parent_id,
        donor_id=donor_id,
        match_id=match_id,
        attempt_id=attempt_id,
        uploaded_by_user_id=user_id,
        filename=filename,
        storage_key=storage_key,
        content_type=normalized_content_type,
        file_size=file_size,
        checksum_sha256=checksum,
        scan_status="pending" if scan_enabled else "clean",
        quarantined=False,
    )
    db.add(attachment)

    _record_shared_entity_activity(
        db,
        attachment,
        "attachment_added",
        user_id,
    )

    # Audit log
    audit_service.log_event(
        db=db,
        org_id=org_id,
        event_type=AuditEventType.ATTACHMENT_UPLOADED,
        actor_user_id=user_id,
        target_type="attachment",
        target_id=attachment_id,
        details={
            "surrogate_id": str(surrogate_id) if surrogate_id else None,
            "intended_parent_id": str(intended_parent_id) if intended_parent_id else None,
            "donor_id": str(donor_id) if donor_id else None,
            "file_ext": ext,
            "file_size": file_size,
        },
    )

    db.flush()

    # Enqueue virus scan job if scanning is enabled
    if scan_enabled:
        ensure_attachment_scan_job(
            db=db,
            org_id=org_id,
            attachment_id=attachment_id,
            commit=False,
        )

    return attachment


def set_donor_profile_photo(
    db: Session,
    *,
    donor: Donor,
    attachment: Attachment,
    user_id: uuid.UUID,
) -> None:
    """Designate one image attachment as the donor profile photo."""
    if (
        attachment.organization_id != donor.organization_id
        or attachment.donor_id != donor.id
        or attachment.deleted_at is not None
    ):
        raise ValueError("Profile photo attachment does not belong to this donor")
    if attachment.content_type not in {"image/png", "image/jpeg"}:
        raise ValueError("Profile photo must be a PNG or JPEG image")

    donor.profile_photo_attachment_id = attachment.id
    donor.updated_at = datetime.now(UTC)
    audit_service.log_event(
        db=db,
        org_id=donor.organization_id,
        event_type=AuditEventType.DONOR_UPDATED,
        actor_user_id=user_id,
        target_type="donor",
        target_id=donor.id,
        details={"updated_fields": ["profile_photo_attachment_id"]},
    )
    db.flush()


def ensure_attachment_scan_job(
    db: Session,
    org_id: uuid.UUID,
    attachment_id: uuid.UUID,
    *,
    commit: bool = False,
) -> bool:
    """
    Ensure a pending/running scan job exists for the attachment.

    Returns:
        True when a new job is enqueued; False when a matching job already exists.
    """
    from app.services import scan_dispatch_service

    attachment_id_str = str(attachment_id)
    now = datetime.now(UTC)
    stale_after_seconds = scan_dispatch_service.scan_stale_lease_seconds()
    in_flight_jobs = (
        db.query(Job)
        .filter(
            Job.organization_id == org_id,
            Job.job_type == JobType.ATTACHMENT_SCAN.value,
            Job.status.in_([JobStatus.PENDING.value, JobStatus.RUNNING.value]),
        )
        .all()
    )
    for job in in_flight_jobs:
        payload = job.payload or {}
        if payload.get("attachment_id") == attachment_id_str:
            if job.status == JobStatus.RUNNING.value:
                return job_service.recover_stale_running_job(
                    db,
                    job=job,
                    stale_before=now - timedelta(seconds=stale_after_seconds),
                    recovered_at=now,
                    error=(
                        "Recovered stale attachment scan job after exceeding "
                        f"{stale_after_seconds}s lease"
                    ),
                    commit=commit,
                )
            return False

    job_service.enqueue_job(
        db=db,
        org_id=org_id,
        job_type=JobType.ATTACHMENT_SCAN,
        payload={"attachment_id": attachment_id_str},
        run_at=now,
        commit=commit,
    )
    return True


def dispatch_attachment_scan_if_needed(
    db: Session,
    org_id: uuid.UUID,
    attachment_id: uuid.UUID,
) -> bool:
    """Directly dispatch a dedicated attachment scan job when needed."""
    from app.services import scan_dispatch_service

    attachment_id_str = str(attachment_id)
    now = datetime.now(UTC)
    stale_after_seconds = scan_dispatch_service.scan_stale_lease_seconds()

    job = (
        db.query(Job)
        .filter(
            Job.organization_id == org_id,
            Job.job_type == JobType.ATTACHMENT_SCAN.value,
            Job.status.in_([JobStatus.PENDING.value, JobStatus.RUNNING.value]),
        )
        .order_by(Job.created_at.desc())
        .all()
    )

    selected_job: Job | None = None
    for candidate in job:
        payload = candidate.payload or {}
        if payload.get("attachment_id") != attachment_id_str:
            continue
        selected_job = candidate
        break

    if selected_job is None:
        selected_job = job_service.enqueue_job(
            db=db,
            org_id=org_id,
            job_type=JobType.ATTACHMENT_SCAN,
            payload={"attachment_id": attachment_id_str},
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
                f"Recovered stale attachment scan job after exceeding {stale_after_seconds}s lease"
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
            raise RuntimeError("Attachment scan job is missing claim identity")
        scan_dispatch_service.dispatch_attachment_scan_job_sync(
            job_id=claimed_job.id,
            attachment_id=attachment_id,
            claim_token=claimed_job.claim_token,
        )
    except scan_dispatch_service.ScanDispatchAmbiguousError:
        logger.warning(
            "Attachment scan dispatch outcome is unknown; preserving claim job_id=%s",
            claimed_job.id,
        )
        return True
    except Exception as exc:
        job_service.mark_job_failed(db, claimed_job, safe_error_text(exc))
        logger.error(
            "Failed to dispatch dedicated attachment scan job %s for attachment %s error=%s",
            claimed_job.id,
            attachment_id,
            exception_summary(exc),
        )
        return False

    return True


def list_attachments(
    db: Session,
    org_id: uuid.UUID,
    surrogate_id: uuid.UUID | None = None,
    intended_parent_id: uuid.UUID | None = None,
    donor_id: uuid.UUID | None = None,
    include_quarantined: bool = False,
    content_type_prefix: str | None = None,
    session=None,
) -> list[Attachment]:
    """List attachments for a case, intended parent, or donor (excludes deleted).

    Args:
        content_type_prefix: Filter by content type prefix (e.g., "image/" for all images)
    """
    query = db.query(Attachment).filter(
        Attachment.organization_id == org_id,
        Attachment.deleted_at.is_(None),
        Attachment.match_id.is_(None),
    )
    if session is not None:
        from app.services import record_scope_service

        query = query.filter(
            record_scope_service.build_linked_visibility_filter(db, session, Attachment)
        )

    if surrogate_id:
        query = query.filter(Attachment.surrogate_id == surrogate_id)
    elif intended_parent_id:
        query = query.filter(Attachment.intended_parent_id == intended_parent_id)
    elif donor_id:
        query = query.filter(Attachment.donor_id == donor_id)

    if not include_quarantined:
        query = query.filter(Attachment.scan_status.notin_(["infected", "error"]))

    if content_type_prefix:
        query = query.filter(Attachment.content_type.startswith(content_type_prefix))

    return query.order_by(Attachment.created_at.desc()).all()


def get_attachment(
    db: Session,
    org_id: uuid.UUID,
    attachment_id: uuid.UUID,
) -> Attachment | None:
    """Get single attachment by ID."""
    return (
        db.query(Attachment)
        .filter(
            Attachment.organization_id == org_id,
            Attachment.id == attachment_id,
            Attachment.deleted_at.is_(None),
        )
        .first()
    )


def get_attachment_by_storage_key(
    db: Session,
    org_id: uuid.UUID,
    storage_key: str,
) -> Attachment | None:
    """Get attachment by storage key (org-scoped)."""
    return (
        db.query(Attachment)
        .filter(
            Attachment.organization_id == org_id,
            Attachment.storage_key == storage_key,
            Attachment.deleted_at.is_(None),
        )
        .first()
    )


def get_download_url(
    db: Session,
    org_id: uuid.UUID,
    attachment_id: uuid.UUID,
    user_id: uuid.UUID,
) -> str | None:
    """Get signed download URL and log access."""
    attachment = get_attachment(db, org_id, attachment_id)
    if not attachment or attachment.scan_status in ("infected", "error"):
        return None
    if getattr(settings, "ATTACHMENT_SCAN_ENABLED", False) and attachment.scan_status != "clean":
        return None

    # Audit log
    ext = attachment.filename.rsplit(".", 1)[-1].lower() if "." in attachment.filename else ""
    audit_service.log_event(
        db=db,
        org_id=org_id,
        event_type=AuditEventType.ATTACHMENT_DOWNLOADED,
        actor_user_id=user_id,
        target_type="attachment",
        target_id=attachment_id,
        details={
            "surrogate_id": str(attachment.surrogate_id) if attachment.surrogate_id else None,
            "intended_parent_id": str(attachment.intended_parent_id)
            if attachment.intended_parent_id
            else None,
            "donor_id": str(attachment.donor_id) if attachment.donor_id else None,
            "file_ext": ext,
            "file_size": attachment.file_size,
        },
    )
    db.flush()

    return generate_signed_url(attachment.storage_key)


def soft_delete_attachment(
    db: Session,
    org_id: uuid.UUID,
    attachment_id: uuid.UUID,
    user_id: uuid.UUID,
) -> bool:
    """Soft-delete an attachment."""
    attachment = get_attachment(db, org_id, attachment_id)
    if not attachment:
        return False

    attachment.deleted_at = datetime.now(UTC)
    attachment.deleted_by_user_id = user_id
    _record_shared_entity_activity(
        db,
        attachment,
        "attachment_deleted",
        user_id,
        occurred_at=attachment.deleted_at,
    )
    if attachment.donor_id:
        donor = (
            db.query(Donor)
            .filter(
                Donor.organization_id == org_id,
                Donor.id == attachment.donor_id,
                Donor.profile_photo_attachment_id == attachment.id,
            )
            .first()
        )
        if donor:
            donor.profile_photo_attachment_id = None
            donor.updated_at = datetime.now(UTC)

    # Audit log
    ext = attachment.filename.rsplit(".", 1)[-1].lower() if "." in attachment.filename else ""
    audit_service.log_event(
        db=db,
        org_id=org_id,
        event_type=AuditEventType.ATTACHMENT_DELETED,
        actor_user_id=user_id,
        target_type="attachment",
        target_id=attachment_id,
        details={
            "surrogate_id": str(attachment.surrogate_id) if attachment.surrogate_id else None,
            "intended_parent_id": str(attachment.intended_parent_id)
            if attachment.intended_parent_id
            else None,
            "donor_id": str(attachment.donor_id) if attachment.donor_id else None,
            "file_ext": ext,
            "file_size": attachment.file_size,
        },
    )

    if attachment.match_id:
        audit_service.log_event(
            db=db,
            org_id=org_id,
            event_type=AuditEventType.ATTACHMENT_DELETED,
            actor_user_id=user_id,
            target_type="match",
            target_id=attachment.match_id,
            details={
                "attachment_id": str(attachment.id),
                "attempt_id": str(attachment.attempt_id) if attachment.attempt_id else None,
            },
        )

    db.flush()
    return True


# =============================================================================
# Virus Scan (called by async worker)
# =============================================================================


def mark_attachment_scanned(
    db: Session,
    attachment_id: uuid.UUID,
    scan_result: str,  # clean | infected | error
) -> None:
    """Update attachment scan status (called by worker)."""
    attachment = db.query(Attachment).filter(Attachment.id == attachment_id).first()
    if not attachment:
        return

    attachment.scan_status = scan_result
    attachment.scanned_at = datetime.now(UTC)

    if scan_result == "clean":
        attachment.quarantined = False
        # Trigger workflow after scan passes (document is now accessible)
        from app.services.workflow_triggers import trigger_document_uploaded

        db.flush()  # Ensure attachment is saved before trigger
        trigger_document_uploaded(db, attachment)
    else:
        attachment.quarantined = True
        if attachment.donor_id:
            donor = (
                db.query(Donor)
                .filter(
                    Donor.organization_id == attachment.organization_id,
                    Donor.id == attachment.donor_id,
                    Donor.profile_photo_attachment_id == attachment.id,
                )
                .first()
            )
            if donor:
                donor.profile_photo_attachment_id = None
                donor.updated_at = datetime.now(UTC)

    db.flush()
