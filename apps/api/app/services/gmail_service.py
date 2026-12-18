"""Gmail sending service.

Uses Gmail API to send emails via user's connected account.
"""

import base64
import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from uuid import UUID

import httpx
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.safe_errors import provider_response_message
from app.core.structured_logging import log_structured_event
from app.db.enums import EmailStatus
from app.db.models import Attachment, EmailLog
from app.services import oauth_service
from app.services.http_service import DEFAULT_RETRY_STATUSES, request_with_retries
from app.types import JsonObject

logger = logging.getLogger(__name__)

GMAIL_SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
GMAIL_MAX_ATTEMPTS = 3
GMAIL_RETRY_BASE_DELAY = 0.5
GMAIL_RETRY_MAX_DELAY = 4.0


def _result_from_log(log: EmailLog) -> JsonObject:
    success = log.status == EmailStatus.SENT.value
    return {
        "success": success,
        "message_id": log.external_id,
        "email_log_id": log.id,
        "error": None if success else (log.error or "Email send failed"),
    }


def _format_gmail_api_error(response: httpx.Response) -> str:
    """Return a user-facing, dependency-free Gmail API error string.

    Avoid leaking tokens or raw request details; only include the status and Google's reason code.
    """
    status = response.status_code
    reason: str | None = None

    try:
        data = response.json()
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                errors_val = err.get("errors")
                if isinstance(errors_val, list) and errors_val:
                    first = errors_val[0]
                    if isinstance(first, dict):
                        reason_val = first.get("reason")
                        if isinstance(reason_val, str) and reason_val.strip():
                            reason = reason_val.strip()
    except Exception:
        # Non-JSON response or unexpected structure.
        pass

    # Google's message text is not stored: only the category, status and reason code.
    base = f"Gmail API error: {provider_response_message(status, reason)}"

    # Add a small, actionable hint for common configuration issues.
    if status == 403 and reason in {"insufficientPermissions", "insufficientAuthenticationScopes"}:
        base = f"{base} Reconnect Gmail to grant send permissions."
    elif status == 403 and reason == "accessNotConfigured":
        base = f"{base} Gmail API may be disabled for your Google OAuth app."

    return base[:500]


def _extract_gmail_error_reason(response: httpx.Response) -> str:
    try:
        data = response.json()
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                errors_val = err.get("errors")
                if isinstance(errors_val, list) and errors_val:
                    first = errors_val[0]
                    if isinstance(first, dict):
                        reason_val = first.get("reason")
                        if isinstance(reason_val, str) and reason_val.strip():
                            return reason_val.strip()[:120]
                status_val = err.get("status")
                if isinstance(status_val, str) and status_val.strip():
                    return status_val.strip()[:120]
    except Exception:
        pass
    return f"http_{response.status_code}"


def _email_log_event_context(
    *,
    email_log: EmailLog,
    org_id: uuid.UUID,
    user_id: str,
    attachment_count: int,
    provider_status_code: int | None = None,
    provider_error_reason: str | None = None,
) -> dict[str, object]:
    return {
        "email_log_id": str(email_log.id),
        "provider": "gmail",
        "provider_status_code": provider_status_code,
        "provider_error_reason": provider_error_reason,
        "org_id": str(org_id),
        "user_id": str(user_id),
        "surrogate_id": str(email_log.surrogate_id) if email_log.surrogate_id else None,
        "template_id": str(email_log.template_id) if email_log.template_id else None,
        "attachment_count": attachment_count,
    }


def _build_raw_message(
    *,
    to: str,
    sender_email: str,
    subject: str,
    body: str,
    html: bool,
    headers: dict[str, str] | None,
    attachments: list[dict[str, object]] | None,
) -> str:
    """Build the base64url MIME message. CPU-bound for large attachments."""
    # Build email message
    if attachments:
        msg = MIMEMultipart("mixed")
        if html:
            alt_part = MIMEMultipart("alternative")
            alt_part.attach(MIMEText(body, "html"))
            msg.attach(alt_part)
        else:
            msg.attach(MIMEText(body))
    else:
        if html:
            msg = MIMEMultipart("alternative")
            msg.attach(MIMEText(body, "html"))
        else:
            msg = MIMEText(body)

    msg["To"] = to
    msg["From"] = sender_email
    msg["Subject"] = subject
    if headers:
        for key, value in headers.items():
            if key and value:
                msg[key] = value

    if attachments:
        for attachment in attachments:
            filename = str(attachment.get("filename") or "attachment")
            content_type = str(attachment.get("content_type") or "application/octet-stream")
            content_bytes = bytes(attachment.get("content_bytes") or b"")

            maintype, subtype = "application", "octet-stream"
            if "/" in content_type:
                maintype, subtype = content_type.split("/", 1)

            part = MIMEBase(maintype, subtype)
            part.set_payload(content_bytes)
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", "attachment", filename=filename)
            part.add_header("Content-Type", content_type, name=filename)
            msg.attach(part)

    # Encode message
    return base64.urlsafe_b64encode(msg.as_bytes()).decode()


async def send_email(
    db: Session,
    user_id: str,
    to: str,
    subject: str,
    body: str,
    html: bool = False,
    headers: dict[str, str] | None = None,
    attachments: list[dict[str, object]] | None = None,
    *,
    max_attempts: int = GMAIL_MAX_ATTEMPTS,
    expected_sender: str | None = None,
) -> JsonObject:
    """Send an email via Gmail API.

    Args:
        db: Database session
        user_id: UUID of the user (as string)
        to: Recipient email address
        subject: Email subject
        body: Email body (plain text or HTML)
        html: If True, body is HTML

    Returns:
        {"success": True, "message_id": "..."} or {"success": False, "error": "..."}
    """
    # Get access token
    access_token = await oauth_service.get_access_token_async(db, uuid.UUID(user_id), "gmail")
    if not access_token:
        return {
            "success": False,
            "error": "Gmail not connected",
            "provider_error_reason": "gmail_not_connected",
        }

    # Get sender email
    integration = oauth_service.get_user_integration(db, uuid.UUID(user_id), "gmail")
    sender_email = integration.account_email if integration else "me"
    if expected_sender is not None and (
        not sender_email or sender_email.casefold() != expected_sender.casefold()
    ):
        return {
            "success": False,
            "error": "Gmail account changed after approval. Review a new draft before sending.",
            "provider_error_reason": "sender_changed",
        }

    try:
        # MIME assembly and base64 of up to 18 MB of attachments run off the event loop.
        raw = await run_in_threadpool(
            _build_raw_message,
            to=to,
            sender_email=sender_email,
            subject=subject,
            body=body,
            html=html,
            headers=headers,
            attachments=attachments,
        )

        # Send via Gmail API (with retries)
        async with httpx.AsyncClient() as client:

            async def request_fn():
                return await client.post(
                    GMAIL_SEND_URL,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Content-Type": "application/json",
                    },
                    json={"raw": raw},
                    timeout=30.0,
                )

            response = await request_with_retries(
                request_fn,
                max_attempts=max_attempts,
                base_delay=GMAIL_RETRY_BASE_DELAY,
                max_delay=GMAIL_RETRY_MAX_DELAY,
            )

        if response.status_code == 401:
            return {
                "success": False,
                "error": "Gmail token expired. Please reconnect.",
                "provider_status_code": 401,
                "provider_error_reason": "token_expired",
            }

        if response.status_code in DEFAULT_RETRY_STATUSES:
            return {
                "success": False,
                "error": f"Gmail API error: {response.status_code}",
                "provider_status_code": response.status_code,
                "provider_error_reason": "retryable_status",
                "delivery_unknown": response.status_code >= 500,
            }

        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict) or not data.get("id"):
            return {
                "success": False,
                "error": "Gmail delivery could not be confirmed",
                "delivery_unknown": True,
            }

        return {
            "success": True,
            "message_id": data.get("id"),
            "thread_id": data.get("threadId"),
            "provider_status_code": response.status_code,
        }
    except httpx.RequestError:
        logger.error("Gmail API request failed")
        return {
            "success": False,
            "error": "Gmail API request failed",
            "provider_error_reason": "request_error",
            "delivery_unknown": True,
        }
    except httpx.HTTPStatusError as e:
        logger.error("Gmail API error: status=%s", e.response.status_code)
        return {
            "success": False,
            "error": _format_gmail_api_error(e.response),
            "provider_status_code": e.response.status_code,
            "provider_error_reason": _extract_gmail_error_reason(e.response),
            "delivery_unknown": e.response.status_code >= 500,
        }
    except Exception:
        logger.error("Gmail send outcome could not be confirmed")
        return {
            "success": False,
            "error": "Gmail delivery could not be confirmed",
            "provider_error_reason": "unexpected_error",
            "delivery_unknown": True,
        }


@dataclass
class _PreparedLoggedSend:
    email_log: EmailLog
    headers: dict[str, str] | None
    provider_attachments: list[dict[str, object]] | None
    attachment_count: int


def _prepare_logged_send(
    db: Session,
    *,
    org_id: uuid.UUID,
    user_id: str,
    to: str,
    subject: str,
    body: str,
    template_id: uuid.UUID | None,
    surrogate_id: uuid.UUID | None,
    idempotency_key: str | None,
    headers: dict[str, str] | None,
    ignore_opt_out: bool,
    attachment_ids: list[uuid.UUID] | None,
    attachments: list[dict[str, object]] | None,
) -> JsonObject | _PreparedLoggedSend:
    """Run the database and storage work before a Gmail send.

    Returns a final result (idempotent replay, missing surrogate, suppression) or the
    pending EmailLog with the loaded attachments and headers. Runs in a worker thread.
    """
    from app.services import email_service, unsubscribe_service

    if idempotency_key:
        existing = (
            db.query(EmailLog)
            .filter(
                EmailLog.organization_id == org_id,
                EmailLog.idempotency_key == idempotency_key,
            )
            .first()
        )
        if existing:
            return _result_from_log(existing)

    resolved_attachments: list[Attachment] = []
    provider_attachments = attachments
    if attachment_ids:
        if not surrogate_id:
            return {
                "success": False,
                "error": "Attachments require a surrogate context",
            }
        resolved_attachments = email_service.resolve_surrogate_email_attachments(
            db=db,
            org_id=org_id,
            surrogate_id=surrogate_id,
            attachment_ids=attachment_ids,
        )

    if email_service.is_email_suppressed(db, org_id, to, ignore_opt_out=ignore_opt_out):
        email_log = EmailLog(
            organization_id=org_id,
            template_id=template_id,
            surrogate_id=surrogate_id,
            recipient_email=to,
            subject=subject,
            body=body,
            status=EmailStatus.SKIPPED.value,
            error="suppressed",
            idempotency_key=idempotency_key,
        )
        db.add(email_log)
        db.commit()
        db.refresh(email_log)
        event_context = _email_log_event_context(
            email_log=email_log,
            org_id=org_id,
            user_id=user_id,
            attachment_count=len(resolved_attachments or provider_attachments or []),
            provider_error_reason="suppressed",
        )
        log_structured_event("email_send_attempt", **event_context)
        log_structured_event("email_send_failure", **event_context)
        return {
            "success": False,
            "error": "Email suppressed",
            "email_log_id": email_log.id,
        }

    email_log = EmailLog(
        organization_id=org_id,
        template_id=template_id,
        surrogate_id=surrogate_id,
        recipient_email=to,
        subject=subject,
        body=body,
        status=EmailStatus.PENDING.value,
        idempotency_key=idempotency_key,
    )
    db.add(email_log)
    try:
        db.flush()
        if resolved_attachments:
            email_service.link_attachments_to_email_log(
                db=db,
                org_id=org_id,
                email_log_id=email_log.id,
                attachments=resolved_attachments,
            )
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = (
            db.query(EmailLog)
            .filter(
                EmailLog.organization_id == org_id,
                EmailLog.idempotency_key == idempotency_key,
            )
            .first()
        )
        if existing:
            return _result_from_log(existing)
        raise
    db.refresh(email_log)

    if resolved_attachments:
        provider_attachments = email_service.load_email_log_provider_attachments(
            db=db,
            org_id=org_id,
            email_log_id=email_log.id,
        )

    if headers is None:
        from app.services import org_service

        org = org_service.get_org_by_id(db, org_id)
        headers = unsubscribe_service.build_list_unsubscribe_headers(
            db,
            org_id=org_id,
            email=to,
            base_url=org_service.get_org_portal_base_url(org),
        )

    attachment_count = len(resolved_attachments or provider_attachments or [])
    log_structured_event(
        "email_send_attempt",
        **_email_log_event_context(
            email_log=email_log,
            org_id=org_id,
            user_id=user_id,
            attachment_count=attachment_count,
        ),
    )
    return _PreparedLoggedSend(
        email_log=email_log,
        headers=headers,
        provider_attachments=provider_attachments,
        attachment_count=attachment_count,
    )


def _record_logged_send_result(
    db: Session,
    *,
    prepared: _PreparedLoggedSend,
    org_id: uuid.UUID,
    user_id: str,
    result: JsonObject,
) -> JsonObject:
    """Store the Gmail outcome on the EmailLog. Runs in a worker thread."""
    email_log = prepared.email_log
    if result.get("success"):
        email_log.status = EmailStatus.SENT.value
        email_log.external_id = result.get("message_id")
        email_log.sent_at = datetime.now(UTC)
        email_log.error = None
    else:
        email_log.status = EmailStatus.FAILED.value
        email_log.error = result.get("error")

    db.commit()
    event_context = _email_log_event_context(
        email_log=email_log,
        org_id=org_id,
        user_id=user_id,
        attachment_count=prepared.attachment_count,
        provider_status_code=result.get("provider_status_code"),
        provider_error_reason=result.get("provider_error_reason"),
    )
    log_structured_event(
        "email_send_success" if result.get("success") else "email_send_failure",
        **event_context,
    )
    return {
        **result,
        "email_log_id": email_log.id,
    }


async def send_email_logged(
    db: Session,
    org_id: uuid.UUID,
    user_id: str,
    to: str,
    subject: str,
    body: str,
    html: bool = False,
    template_id: uuid.UUID | None = None,
    surrogate_id: uuid.UUID | None = None,
    idempotency_key: str | None = None,
    headers: dict[str, str] | None = None,
    ignore_opt_out: bool = False,
    attachment_ids: list[uuid.UUID] | None = None,
    attachments: list[dict[str, object]] | None = None,
) -> JsonObject:
    """Send a Gmail email with EmailLog tracking + idempotency.

    The Session work and the attachment reads run in a worker thread, one step at a
    time, so the event loop never waits on them and never shares the Session.
    """
    prepared = await run_in_threadpool(
        _prepare_logged_send,
        db,
        org_id=org_id,
        user_id=user_id,
        to=to,
        subject=subject,
        body=body,
        template_id=template_id,
        surrogate_id=surrogate_id,
        idempotency_key=idempotency_key,
        headers=headers,
        ignore_opt_out=ignore_opt_out,
        attachment_ids=attachment_ids,
        attachments=attachments,
    )
    if not isinstance(prepared, _PreparedLoggedSend):
        return prepared

    result = await send_email(
        db=db,
        user_id=user_id,
        to=to,
        subject=subject,
        body=body,
        html=html,
        headers=prepared.headers,
        attachments=prepared.provider_attachments,
    )
    return await run_in_threadpool(
        _record_logged_send_result,
        db,
        prepared=prepared,
        org_id=org_id,
        user_id=user_id,
        result=result,
    )


class GmailEmailSender:
    key = "gmail"

    def __init__(self, user_id: UUID) -> None:
        self.user_id = user_id

    async def send_email_logged(
        self,
        *,
        db: Session,
        org_id: uuid.UUID,
        to_email: str,
        subject: str,
        html: str,
        text: str | None = None,
        from_email: str | None = None,
        template_id: uuid.UUID | None = None,
        surrogate_id: uuid.UUID | None = None,
        idempotency_key: str | None = None,
        attachments: list[dict[str, object]] | None = None,
    ) -> JsonObject:
        _ = text
        _ = from_email
        return await send_email_logged(
            db=db,
            org_id=org_id,
            user_id=str(self.user_id),
            to=to_email,
            subject=subject,
            body=html,
            html=True,
            template_id=template_id,
            surrogate_id=surrogate_id,
            idempotency_key=idempotency_key,
            attachments=attachments,
        )
