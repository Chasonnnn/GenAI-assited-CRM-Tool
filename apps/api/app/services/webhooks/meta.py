"""Meta webhook handler."""

from __future__ import annotations

import json
import logging

from fastapi import HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.core.security import verify_secret
from app.db.enums import JobType
from app.services import job_service, meta_api, meta_page_service

logger = logging.getLogger(__name__)


class MetaWebhookHandler:
    def verify(self, mode: str | None, token: str | None, challenge: str | None):
        """
        Meta webhook verification endpoint.

        When you configure the webhook in Meta, it sends a GET request
        with a challenge that must be echoed back as PLAIN TEXT (not JSON).
        """
        if mode == "subscribe" and token == settings.META_VERIFY_TOKEN.get_secret_value():
            return PlainTextResponse(challenge or "")

        logger.warning("Meta webhook verification failed: mode=%s", mode)
        raise HTTPException(status_code=403, detail="Verification failed")

    async def handle(self, request: Request, db: Session, **kwargs) -> dict:
        """
        Receive Meta Lead Ads webhook.

        Security:
        - Validates X-Hub-Signature-256 HMAC (except in test mode)
        - Validates payload size
        - Validates page_id is mapped

        Processing:
        - Enqueues async jobs for lead fetching (idempotent via DB constraint)
        - Returns 200 fast before heavy DB work
        """
        # 1. Check payload size
        content_length = request.headers.get("content-length", "0")
        try:
            if int(content_length) > settings.META_WEBHOOK_MAX_PAYLOAD_BYTES:
                raise HTTPException(413, "Payload too large")
        except ValueError:
            pass

        # 2. Get raw body for signature verification
        body = await request.body()
        signature = request.headers.get("X-Hub-Signature-256", "")
        # Page lookups and job inserts use the sync Session; run them in the
        # threadpool so they do not block the event loop.
        return await run_in_threadpool(self._handle_body, db, body, signature)

    def _handle_body(self, db: Session, body: bytes, signature: str) -> dict:
        # Fallback size check in case Content-Length is missing/incorrect
        if len(body) > settings.META_WEBHOOK_MAX_PAYLOAD_BYTES:
            raise HTTPException(413, "Payload too large")

        # 3. Validate signature (skip in test mode)
        if not settings.META_TEST_MODE:
            if not signature:
                logger.warning("Meta webhook missing signature")
                raise HTTPException(403, "Missing signature")
            if not meta_api.verify_signature(body, signature):
                logger.warning("Meta webhook invalid signature")
                raise HTTPException(403, "Invalid signature")

        # 4. Parse payload
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            raise HTTPException(400, "Invalid JSON")

        # 5. Validate object type
        if data.get("object") != "page":
            logger.warning("Meta webhook invalid object: %s", data.get("object"))
            raise HTTPException(400, f"Invalid object: {data.get('object')}")

        # 6. Process entries
        jobs_created = 0
        jobs_skipped = 0

        for entry in data.get("entry", []):
            page_id = str(entry.get("id", ""))
            if not page_id:
                continue

            # Validate page_id is mapped to an org
            mapping = meta_page_service.get_active_mapping_by_page_id(db, page_id)

            if not mapping:
                logger.info("Meta webhook: unmapped page_id=%s", page_id)
                continue

            for change in entry.get("changes", []):
                if change.get("field") != "leadgen":
                    continue

                value = change.get("value", {})
                leadgen_id = value.get("leadgen_id")

                if not leadgen_id:
                    logger.warning("Meta webhook: missing leadgen_id in change")
                    continue

                # Idempotent job creation via DB unique constraint
                job_key = f"meta_lead_fetch:{page_id}:{leadgen_id}"

                job = job_service.enqueue_job_if_absent(
                    db,
                    org_id=mapping.organization_id,
                    job_type=JobType.META_LEAD_FETCH,
                    payload={
                        "leadgen_id": leadgen_id,
                        "page_id": page_id,
                    },
                    idempotency_key=job_key,
                )
                if job is not None:
                    jobs_created += 1
                    logger.info("Meta webhook: enqueued job for leadgen_id=%s", leadgen_id)
                else:
                    jobs_skipped += 1
                    logger.info("Meta webhook: duplicate job skipped for leadgen_id=%s", leadgen_id)

        return {
            "status": "ok",
            "jobs_enqueued": jobs_created,
            "jobs_skipped": jobs_skipped,
        }


async def simulate_meta_webhook(request: Request, db: Session) -> dict:
    """
    Simulate a Meta webhook for testing.

    Only works in test mode. Requires X-Dev-Secret header.
    """
    if not settings.META_TEST_MODE:
        raise HTTPException(403, "Only available in test mode")

    dev_secret = request.headers.get("X-Dev-Secret", "")
    if not verify_secret(dev_secret, settings.DEV_SECRET.get_secret_value()):
        raise HTTPException(403, "Invalid dev secret")

    return await run_in_threadpool(_enqueue_simulated_lead, db)


def _enqueue_simulated_lead(db: Session) -> dict:
    # Create a mock webhook payload
    import uuid

    mock_leadgen_id = str(uuid.uuid4())

    # Find any active page mapping (or use mock)
    mapping = meta_page_service.get_first_active_mapping(db)

    page_id = mapping.page_id if mapping else "mock_page_456"
    org_id = mapping.organization_id if mapping else None

    if not org_id:
        raise HTTPException(400, "No active page mapping found. Create one first.")

    # Enqueue the job
    job_key = f"meta_lead_fetch:{page_id}:{mock_leadgen_id}"

    job = job_service.enqueue_job_if_absent(
        db,
        org_id=org_id,
        job_type=JobType.META_LEAD_FETCH,
        payload={
            "leadgen_id": mock_leadgen_id,
            "page_id": page_id,
        },
        idempotency_key=job_key,
    )
    if job is None:
        return {"status": "ok", "message": "Duplicate job already exists"}
    return {
        "status": "ok",
        "job_id": str(job.id),
        "leadgen_id": mock_leadgen_id,
        "page_id": page_id,
        "message": "Job enqueued. Run worker to process.",
    }
