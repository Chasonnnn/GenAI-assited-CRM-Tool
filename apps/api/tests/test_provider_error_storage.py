"""Provider and HTTP client failures are stored and returned as a fixed category sentence.

Each test runs a real client (httpx, httpx2 under google-genai, boto3) over a
local transport or stub whose error holds a marker in the request URL query and
in the response body. The stored row and the API response carry the sentence
for the failure category and never the marker.
"""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import boto3
import httpx
import httpx2
import pytest
from botocore.stub import Stubber
from google import genai
from google.genai import types

from app.core.encryption import encrypt_token
from app.core.safe_errors import (
    PROVIDER_ERROR_SENTENCES,
    ProviderErrorCategory,
    safe_error_text,
)
from app.db.enums import JobStatus, JobType
from app.db.models import (
    AISettings,
    Attachment,
    EmailDeliveryAttempt,
    IntegrationErrorRollup,
    IntegrationHealth,
    InterviewAttachment,
    Job,
    MetaAdAccount,
    MetaOAuthConnection,
    MetaPageMapping,
    Surrogate,
    SystemAlert,
)
from app.services import ai_provider, ai_settings_service

BODY_MARKER = "stored-body-marker-4c1d"
URL_MARKER = "stored-url-marker-8e2a"
Category = ProviderErrorCategory
SENTENCES = PROVIDER_ERROR_SENTENCES


def _assert_safe(text: str | None, category: ProviderErrorCategory) -> None:
    assert text, "nothing was stored"
    assert URL_MARKER not in text
    assert BODY_MARKER not in text
    assert SENTENCES[category] in text, text


def _client_error(status: int, body: dict | None = None) -> httpx.HTTPStatusError:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json=body or {"error": {"message": BODY_MARKER}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        response = client.get(f"https://provider.test/v1/items?access_token={URL_MARKER}")
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        assert URL_MARKER in str(exc)  # the client exception text really holds the secret
        return exc
    raise AssertionError("raise_for_status did not raise")


def _transport_error(exc_type: type[httpx.TransportError]) -> httpx.TransportError:
    def handler(request: httpx.Request) -> httpx.Response:
        raise exc_type(f"failed for {request.url} {BODY_MARKER}", request=request)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        try:
            client.get(f"https://provider.test/v1/items?access_token={URL_MARKER}")
        except exc_type as exc:
            assert URL_MARKER in str(exc)
            return exc
    raise AssertionError("the transport did not raise")


@pytest.fixture
def alerts_in_test_db(db, monkeypatch):
    """Write isolated alerts into the test transaction so the API can read them."""
    from app.services import alert_service

    def record(**kwargs):
        alert = alert_service.create_or_update_alert(db=db, **kwargs)
        db.commit()
        return alert

    monkeypatch.setattr(alert_service, "record_alert_isolated", record)


@pytest.fixture
def captured_alerts(monkeypatch):
    """Capture isolated alerts for paths that roll the request session back first."""
    from app.services import alert_service

    alerts: list[dict] = []
    monkeypatch.setattr(alert_service, "record_alert_isolated", lambda **k: alerts.append(k))
    return alerts


def _alert_messages(db, org_id) -> list[str]:
    return [a.message for a in db.query(SystemAlert).filter_by(organization_id=org_id).all()]


async def _api_alert_messages(authed_client) -> list[str]:
    response = await authed_client.get("/ops/alerts")
    assert response.status_code == 200
    return [item["message"] for item in response.json()["items"]]


# ---------------------------------------------------------------------------
# Category sentences
# ---------------------------------------------------------------------------


def test_one_plain_sentence_per_category():
    assert dict(SENTENCES) == {
        Category.TIMEOUT: "The provider did not respond in time.",
        Category.RATE_LIMIT: "The provider rate limit or quota was reached.",
        Category.AUTHORIZATION: "The provider rejected the key or the access.",
        Category.UNAVAILABLE: "The provider is not available now.",
        Category.INVALID_REQUEST: "The provider rejected the request.",
        Category.UNKNOWN: "The provider request failed.",
    }


@pytest.mark.parametrize(
    ("status", "category"),
    [
        (400, Category.INVALID_REQUEST),
        (401, Category.AUTHORIZATION),
        (403, Category.AUTHORIZATION),
        (404, Category.INVALID_REQUEST),
        (408, Category.TIMEOUT),
        (429, Category.RATE_LIMIT),
        (500, Category.UNAVAILABLE),
        (503, Category.UNAVAILABLE),
        (504, Category.TIMEOUT),
    ],
)
def test_client_status_errors_store_the_category_sentence(status, category):
    text = safe_error_text(_client_error(status))

    _assert_safe(text, category)
    assert text.endswith(f"(HTTPStatusError status={status})")


@pytest.mark.parametrize(
    ("exc_type", "category"),
    [
        (httpx.ReadTimeout, Category.TIMEOUT),
        (httpx.ConnectTimeout, Category.TIMEOUT),
        (httpx.ConnectError, Category.UNAVAILABLE),
        (httpx.RemoteProtocolError, Category.UNAVAILABLE),
    ],
)
def test_client_transport_errors_store_the_category_sentence(exc_type, category):
    _assert_safe(safe_error_text(_transport_error(exc_type)), category)


def test_provider_sdk_errors_store_the_category_sentence():
    from google.genai import errors as genai_errors

    body = {"error": {"code": 429, "message": BODY_MARKER, "status": "RESOURCE_EXHAUSTED"}}
    exc = genai_errors.ClientError(429, body)
    assert BODY_MARKER in str(exc)

    text = safe_error_text(exc)

    _assert_safe(text, Category.RATE_LIMIT)
    assert "(ClientError status=429 code=RESOURCE_EXHAUSTED)" in text


def test_app_authored_errors_keep_their_text():
    for message in ("Page token unavailable", "cancelled", "Transcription timed out"):
        assert safe_error_text(RuntimeError(message)) == message
    assert safe_error_text(ValueError("Mailbox sync failed")) == "Mailbox sync failed"


@pytest.mark.parametrize("link", ["cause", "context"])
def test_app_wrapper_of_a_provider_error_stores_the_sentence(link):
    """An app exception can copy the provider text into its own message."""
    try:
        try:
            raise _client_error(503)
        except httpx.HTTPStatusError as exc:
            if link == "cause":
                raise RuntimeError(f"Mailbox sync failed: {exc}") from exc
            raise RuntimeError(f"Mailbox sync failed: {exc}")  # noqa: B904 - implicit context
    except RuntimeError as wrapped:
        assert URL_MARKER in str(wrapped)
        text = safe_error_text(wrapped)

    _assert_safe(text, Category.UNAVAILABLE)
    assert text.endswith("(HTTPStatusError status=503)")


# ---------------------------------------------------------------------------
# AI chat reply and its system alert
# ---------------------------------------------------------------------------


@pytest.fixture
def genai_error_transport(monkeypatch):
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        body = {"error": {"code": 400, "message": BODY_MARKER, "status": "INVALID_ARGUMENT"}}
        return httpx2.Response(400, json=body)

    real_client = genai.Client

    def make_client(**kwargs):
        options = kwargs.pop("http_options", types.HttpOptions())
        options.httpx_async_client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
        return real_client(**kwargs, http_options=options)

    monkeypatch.setattr(ai_provider.genai, "Client", make_client)
    return seen


def _enable_ai(db, org_id, user_id) -> None:
    db.add(
        AISettings(
            organization_id=org_id,
            is_enabled=True,
            provider="gemini",
            model="gemini-3.8-flash",
            current_version=1,
            anonymize_pii=False,
            consent_accepted_at=datetime.now(UTC),
            consent_accepted_by=user_id,
            api_key_encrypted=ai_settings_service.encrypt_api_key("sk-test"),
        )
    )
    db.flush()
    db.commit()


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/ai/chat", "/ai/chat/stream"])
async def test_ai_chat_reply_and_alert_carry_the_sentence(
    authed_client, db, test_org, test_user, genai_error_transport, captured_alerts, path
):
    _enable_ai(db, test_org.id, test_user.id)

    response = await authed_client.post(path, json={"message": "Hi"})

    assert response.status_code == 200
    assert len(genai_error_transport) == 1
    assert BODY_MARKER not in response.text
    assert f"AI error: {SENTENCES[Category.INVALID_REQUEST]}" in response.text
    assert len(captured_alerts) == 1
    _assert_safe(captured_alerts[0]["message"], Category.INVALID_REQUEST)
    assert "ClientError status=400 code=INVALID_ARGUMENT" in captured_alerts[0]["message"]


# ---------------------------------------------------------------------------
# Interview transcription_error
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_transcription_storage_failure_stores_the_sentence(
    authed_client, db, test_org, test_user, default_stage, alerts_in_test_db, monkeypatch
):
    from app.core.config import settings
    from app.schemas.interview import InterviewCreate
    from app.services import interview_service, transcription_service

    _enable_ai(db, test_org.id, test_user.id)
    surrogate = Surrogate(
        id=uuid4(),
        surrogate_number=f"S{uuid4().int % 90000 + 10000:05d}",
        organization_id=test_org.id,
        stage_id=default_stage.id,
        status_label="new_unread",
        source="manual",
        owner_type="user",
        owner_id=test_user.id,
        full_name="Test Candidate",
        email="candidate@test.com",
        email_hash=uuid4().hex,
    )
    db.add(surrogate)
    db.flush()
    interview = interview_service.create_interview(
        db=db,
        org_id=test_org.id,
        surrogate_id=surrogate.id,
        user_id=test_user.id,
        data=InterviewCreate(
            interview_type="phone",
            conducted_at=datetime.now(UTC),
            duration_minutes=30,
            transcript_json=None,
            status="completed",
        ),
    )
    attachment = Attachment(
        id=uuid4(),
        organization_id=test_org.id,
        surrogate_id=surrogate.id,
        uploaded_by_user_id=test_user.id,
        filename="call.mp3",
        storage_key=f"{test_org.id}/{surrogate.id}/call.mp3",
        content_type="audio/mpeg",
        file_size=2048,
        checksum_sha256=uuid4().hex * 2,
        scan_status="clean",
        quarantined=False,
    )
    db.add(attachment)
    db.flush()
    db.add(
        InterviewAttachment(
            id=uuid4(),
            interview_id=interview.id,
            attachment_id=attachment.id,
            organization_id=test_org.id,
        )
    )
    db.flush()

    s3 = boto3.client(
        "s3",
        region_name="us-east-1",
        aws_access_key_id="test-key-id",
        aws_secret_access_key="test-secret",
    )
    stubber = Stubber(s3)
    stubber.add_client_error(
        "get_object",
        service_error_code="AccessDenied",
        service_message=f"Denied https://bucket.test/k?X-Amz-Signature={URL_MARKER} {BODY_MARKER}",
        http_status_code=403,
    )
    stubber.activate()
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "s3", raising=False)
    monkeypatch.setattr(settings, "S3_BUCKET", "crm-attachments", raising=False)
    monkeypatch.setattr(transcription_service, "_get_s3_client", lambda: s3)

    response = await authed_client.post(
        f"/interviews/{interview.id}/attachments/{attachment.id}/transcribe",
        json={"language": "en"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "failed"
    _assert_safe(payload["error"], Category.AUTHORIZATION)
    assert "status=403 code=AccessDenied" in payload["error"]
    link = db.query(InterviewAttachment).filter_by(attachment_id=attachment.id).one()
    _assert_safe(link.transcription_error, Category.AUTHORIZATION)
    assert link.transcription_error.startswith("Unexpected error: ")
    status = await authed_client.get(
        f"/interviews/{interview.id}/attachments/{attachment.id}/transcription"
    )
    assert status.status_code == 200
    _assert_safe(status.json()["error"], Category.AUTHORIZATION)
    stored = _alert_messages(db, test_org.id)
    assert len(stored) == 1
    _assert_safe(stored[0], Category.AUTHORIZATION)


# ---------------------------------------------------------------------------
# Worker: jobs.last_error, integration health, error rollup and alert
# ---------------------------------------------------------------------------


class _CtxSession:
    def __init__(self, db):
        self._db = db

    def __enter__(self):
        return self._db

    def __exit__(self, exc_type, exc, tb):
        return False


@pytest.fixture
def worker_db(db_engine):
    """A session whose rollbacks stay inside the test transaction, as the worker expects."""
    from sqlalchemy.orm import Session

    connection = db_engine.connect()
    outer_transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        if outer_transaction.is_active:
            outer_transaction.rollback()
        connection.close()


@pytest.mark.asyncio
async def test_worker_failure_stores_the_sentence(worker_db, monkeypatch):
    from app import worker
    from app.db.models import Organization
    from app.services import alert_service, job_service, ops_service

    db = worker_db
    org = Organization(id=uuid4(), name="Worker Org", slug=f"worker-{uuid4().hex[:8]}")
    db.add(org)
    db.commit()
    job = job_service.schedule_job(db, org.id, JobType.META_SPEND_SYNC, payload={})
    job.attempts = 2
    job.max_attempts = 3
    db.commit()

    def record_alert(**kwargs):
        alert = alert_service.create_or_update_alert(db=db, **kwargs)
        db.commit()
        return alert

    monkeypatch.setattr(alert_service, "record_alert_isolated", record_alert)
    monkeypatch.setattr(worker, "SessionLocal", lambda: _CtxSession(db))
    monkeypatch.setattr(worker, "WORKER_JOB_TYPES", [JobType.META_SPEND_SYNC.value])
    monkeypatch.setattr(worker, "POLL_INTERVAL_SECONDS", 0)
    monkeypatch.setattr(
        worker, "maybe_schedule_google_calendar_sync_jobs", lambda *a, **k: datetime.now(UTC)
    )
    monkeypatch.setattr(worker, "maybe_schedule_gmail_sync_jobs", lambda *a, **k: datetime.now(UTC))
    monkeypatch.setattr(
        worker.job_service,
        "recover_stale_resend_reconciliation_jobs",
        lambda *a, **k: SimpleNamespace(inspected=0, requeued=0, failed=0, resolved=0),
    )
    monkeypatch.setattr(worker, "_start_claim_heartbeat", lambda **_kwargs: None)

    async def process(session, claimed):
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(400, json={"error": {"message": BODY_MARKER, "code": 100}})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            response = await client.get(
                f"https://graph.test/v24.0/act_1/insights?access_token={URL_MARKER}"
            )
            response.raise_for_status()

    async def stop(_seconds):
        raise RuntimeError("stop-loop")

    monkeypatch.setattr(worker, "process_job", process)
    monkeypatch.setattr(worker.asyncio, "sleep", stop)

    with pytest.raises(RuntimeError, match="stop-loop"):
        await worker.worker_loop()

    db.refresh(job)
    assert job.status == JobStatus.FAILED.value
    _assert_safe(job.last_error, Category.INVALID_REQUEST)
    health = db.query(IntegrationHealth).filter_by(organization_id=org.id).one()
    _assert_safe(health.last_error, Category.INVALID_REQUEST)
    rollup = db.query(IntegrationErrorRollup).filter_by(organization_id=org.id).one()
    _assert_safe(rollup.last_error, Category.INVALID_REQUEST)
    stored = _alert_messages(db, org.id)
    assert len(stored) == 1
    _assert_safe(stored[0], Category.INVALID_REQUEST)
    # GET /ops/health and GET /ops/alerts return these service results field for field.
    for item in ops_service.list_integration_health(db, org.id):
        _assert_safe(item["last_error"], Category.INVALID_REQUEST)
    alerts, _total = alert_service.list_alerts(db=db, org_id=org.id)
    for alert in alerts:
        _assert_safe(alert.message, Category.INVALID_REQUEST)


def test_worker_rate_limit_backoff_still_reads_the_stored_sentence():
    from app import worker

    job = SimpleNamespace(job_type=JobType.META_SPEND_SYNC.value)

    assert worker._is_meta_rate_limit_error(job, safe_error_text(_client_error(429))) is True
    assert worker._is_meta_rate_limit_error(job, safe_error_text(_client_error(400))) is False


# ---------------------------------------------------------------------------
# Meta: page and ad account last_error, OAuth connection last_error
# ---------------------------------------------------------------------------


@pytest.fixture
def meta_graph_error(monkeypatch):
    """Answer every Graph request with an error that echoes the request."""
    from app.services import meta_api

    state = {"status": 400, "code": 190}
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        body = {
            "error": {
                "message": f"{BODY_MARKER} {request.url}",
                "type": "OAuthException",
                "code": state["code"],
            }
        }
        return httpx.Response(state["status"], json=body)

    real_client = httpx.AsyncClient

    def make_client(*args, **kwargs):
        return real_client(*args, transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(meta_api.settings, "META_TEST_MODE", False)
    monkeypatch.setattr(meta_api.httpx, "AsyncClient", make_client)
    return SimpleNamespace(state=state, seen=seen)


def _meta_connection(db, org_id, user_id) -> MetaOAuthConnection:
    connection = MetaOAuthConnection(
        organization_id=org_id,
        meta_user_id=f"meta-{uuid4().hex[:8]}",
        meta_user_name="Meta User",
        access_token_encrypted=encrypt_token("connection-token"),
        granted_scopes=["ads_management"],
        connected_by_user_id=user_id,
        is_active=True,
    )
    db.add(connection)
    db.flush()
    return connection


@pytest.mark.asyncio
async def test_meta_form_sync_stores_the_sentence_on_page_and_connection(
    authed_client, db, test_org, test_user, meta_graph_error, monkeypatch
):
    from app.services import meta_sync_service, meta_token_service

    connection = _meta_connection(db, test_org.id, test_user.id)
    page = MetaPageMapping(organization_id=test_org.id, page_id="page_marker", is_active=True)
    db.add(page)
    db.commit()
    monkeypatch.setattr(
        meta_sync_service.meta_token_service,
        "get_token_for_page",
        lambda *_a, **_k: SimpleNamespace(
            token=f"page-token-{URL_MARKER}", connection_id=connection.id
        ),
    )

    result = await meta_sync_service.sync_forms(db, test_org.id, page_id="page_marker")

    assert result["forms_synced"] == 0
    assert URL_MARKER in meta_graph_error.seen[0].headers["Authorization"]
    assert URL_MARKER not in str(meta_graph_error.seen[0].url)
    db.refresh(page)
    db.refresh(connection)
    _assert_safe(page.last_error, Category.AUTHORIZATION)
    assert page.last_error.startswith("Meta API 400: ")
    assert "code=190" in page.last_error
    _assert_safe(connection.last_error, Category.AUTHORIZATION)
    assert connection.last_error_code == meta_token_service.ErrorCategory.AUTH.value

    pages = await authed_client.get("/admin/meta-pages")
    assert pages.status_code == 200
    _assert_safe(
        next(p for p in pages.json() if p["page_id"] == "page_marker")["last_error"],
        Category.AUTHORIZATION,
    )
    connections = await authed_client.get("/integrations/meta/connections")
    assert connections.status_code == 200
    assert BODY_MARKER not in connections.text and URL_MARKER not in connections.text
    assert SENTENCES[Category.AUTHORIZATION] in connections.text


@pytest.mark.asyncio
async def test_meta_hierarchy_sync_stores_the_sentence_on_ad_account(
    authed_client, db, test_org, test_user, meta_graph_error, monkeypatch
):
    from app.services import meta_sync_service, meta_token_service

    meta_graph_error.state.update(status=400, code=17)
    connection = _meta_connection(db, test_org.id, test_user.id)
    account = MetaAdAccount(
        organization_id=test_org.id,
        ad_account_external_id="act_marker",
        ad_account_name="Marker Account",
        is_active=True,
    )
    db.add(account)
    db.commit()
    monkeypatch.setattr(
        meta_sync_service.meta_token_service,
        "get_token_for_ad_account",
        lambda *_a, **_k: SimpleNamespace(
            token=f"account-token-{URL_MARKER}", connection_id=connection.id
        ),
    )

    result = await meta_sync_service.sync_hierarchy(db, account, full_sync=True)

    assert result["error"]
    assert BODY_MARKER not in result["error"] and URL_MARKER not in result["error"]
    db.refresh(account)
    db.refresh(connection)
    _assert_safe(account.last_error, Category.RATE_LIMIT)
    assert "code=17" in account.last_error
    # Rate-limit handling still reads the stored text.
    assert (
        meta_token_service.classify_meta_error(Exception(account.last_error))
        == meta_token_service.ErrorCategory.RATE_LIMIT
    )
    assert connection.last_error_code == meta_token_service.ErrorCategory.RATE_LIMIT.value

    status = await authed_client.get("/admin/meta/sync/status")
    assert status.status_code == 200
    _assert_safe(
        next(a for a in status.json() if a["ad_account_id"] == str(account.id))["last_error"],
        Category.RATE_LIMIT,
    )


@pytest.mark.asyncio
async def test_meta_lead_fetch_returns_the_sentence(meta_graph_error):
    from app.services import meta_api

    meta_graph_error.state.update(status=500, code=2)

    data, error = await meta_api.fetch_lead_details("lead_1", f"token-{URL_MARKER}")

    assert data is None
    _assert_safe(error, Category.UNAVAILABLE)
    assert error.startswith("Meta API 500: ")


def test_meta_token_error_from_a_client_exception_stores_the_sentence(db, test_org, test_user):
    from app.services import meta_token_service

    connection = _meta_connection(db, test_org.id, test_user.id)

    meta_token_service.mark_token_error(db, connection.id, _client_error(401))

    db.refresh(connection)
    _assert_safe(connection.last_error, Category.AUTHORIZATION)


# ---------------------------------------------------------------------------
# Ticketing: mailbox gmail_watch_last_error
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("failure", ["http_error", "transport_error"])
def test_gmail_watch_failure_stores_the_sentence(db, test_org, monkeypatch, failure):
    from app.db.models import Mailbox
    from app.db.models.ticketing import MailboxKind, MailboxProvider
    from app.services import ticketing_service

    mailbox = Mailbox(
        id=uuid4(),
        organization_id=test_org.id,
        kind=MailboxKind.JOURNAL,
        provider=MailboxProvider.GMAIL,
        email_address=f"journal-{uuid4().hex[:6]}@example.com",
        is_enabled=True,
    )
    db.add(mailbox)
    db.commit()

    def handler(request: httpx.Request) -> httpx.Response:
        if failure == "transport_error":
            raise httpx.ConnectError(f"{request.url}?token={URL_MARKER}", request=request)
        body = {
            "error": {
                "code": 403,
                "message": BODY_MARKER,
                "errors": [{"reason": "insufficientPermissions", "message": BODY_MARKER}],
            }
        }
        return httpx.Response(403, json=body)

    real_client = httpx.Client
    monkeypatch.setattr(
        ticketing_service.httpx,
        "Client",
        lambda *a, **k: real_client(*a, transport=httpx.MockTransport(handler), **k),
    )
    monkeypatch.setattr(ticketing_service.settings, "GMAIL_PUSH_TOPIC", "projects/p/topics/t")
    monkeypatch.setattr(
        ticketing_service, "_mailbox_access_token", lambda *_a: f"token-{URL_MARKER}"
    )

    with pytest.raises(Exception):  # noqa: B017 - the job retries on any failure
        ticketing_service.process_mailbox_watch_refresh(
            db, organization_id=test_org.id, mailbox_id=mailbox.id
        )

    db.refresh(mailbox)
    if failure == "http_error":
        _assert_safe(mailbox.gmail_watch_last_error, Category.AUTHORIZATION)
        assert "code=insufficientPermissions" in mailbox.gmail_watch_last_error
    else:
        _assert_safe(mailbox.gmail_watch_last_error, Category.UNAVAILABLE)


def test_gmail_send_error_text_holds_no_google_message():
    from app.services import gmail_service

    def handler(request: httpx.Request) -> httpx.Response:
        body = {
            "error": {
                "code": 403,
                "message": BODY_MARKER,
                "errors": [{"reason": "insufficientPermissions", "message": BODY_MARKER}],
            }
        }
        return httpx.Response(403, json=body)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        response = client.post(f"https://gmail.test/send?key={URL_MARKER}")

    text = gmail_service._format_gmail_api_error(response)

    _assert_safe(text, Category.AUTHORIZATION)
    assert text.startswith("Gmail API error: ")
    assert text.endswith("Reconnect Gmail to grant send permissions.")


# ---------------------------------------------------------------------------
# Workflow action error (workflow.last_error, execution.error_message) and alert
# ---------------------------------------------------------------------------


def test_workflow_action_client_failure_returns_the_sentence(monkeypatch, captured_alerts):
    from app.db.models import IntakeLead
    from app.services import form_intake_service
    from app.services.workflow_engine_adapters import DefaultWorkflowDomainAdapter

    alerts = captured_alerts

    def promote(**_kwargs):
        raise _client_error(503)

    monkeypatch.setattr(form_intake_service, "promote_intake_lead", promote)
    lead = IntakeLead(id=uuid4(), organization_id=uuid4(), created_by_user_id=uuid4())

    result = DefaultWorkflowDomainAdapter().execute_action(
        Mock(),
        {"action_type": "promote_intake_lead"},
        lead,
        "intake_lead",
        event_id=uuid4(),
        depth=2,
        workflow_owner_id=uuid4(),
    )

    assert result["success"] is False
    # workflow_engine_core copies this text into workflow.last_error and execution.error_message.
    _assert_safe(result["error"], Category.UNAVAILABLE)
    assert len(alerts) == 1
    _assert_safe(alerts[0]["message"], Category.UNAVAILABLE)


# --- Repair round 1: Resend send errors, scan dispatch, Google Tasks probe ---


def _resend_error_transport(monkeypatch, status: int, body: dict) -> list[httpx.Request]:
    from app.services import resend_transport

    seen: list[httpx.Request] = []
    real_client = httpx.AsyncClient

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json=body)

    monkeypatch.setattr(
        resend_transport.httpx,
        "AsyncClient",
        lambda *a, **k: real_client(*a, transport=httpx.MockTransport(handler), **k),
    )
    return seen


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "name", "category"),
    [
        (422, "validation_error", Category.INVALID_REQUEST),
        (403, "invalid_api_key", Category.AUTHORIZATION),
        (429, "daily_quota_exceeded", Category.RATE_LIMIT),
    ],
)
async def test_resend_send_error_keeps_status_and_type_but_not_the_body(
    monkeypatch, status, name, category
):
    from app.services import resend_transport

    seen = _resend_error_transport(
        monkeypatch,
        status,
        {"statusCode": status, "name": name, "message": f"Invalid to field: {BODY_MARKER}"},
    )

    result = await resend_transport.send_email(
        api_key="re_test", payload={"to": ["person@example.com"]}, idempotency_key="k-1"
    )

    assert len(seen) == 1
    assert result.success is False
    assert result.status_code == status
    assert result.error_type == name
    _assert_safe(result.error, category)
    assert result.error.startswith(f"Resend API error: {status}.")
    assert f"code={name}" in result.error


@pytest.mark.asyncio
async def test_resend_send_error_is_stored_without_the_body(monkeypatch, db, test_org, test_user):
    from app.services import email_delivery_dispatch
    from tests.test_email_delivery_dispatch import _queue_campaign_claim

    _resend_error_transport(
        monkeypatch,
        422,
        {"statusCode": 422, "name": "validation_error", "message": f"Bad to: {BODY_MARKER}"},
    )
    queued, claim, _campaign, recipient = _queue_campaign_claim(db, test_org, test_user)

    await email_delivery_dispatch.dispatch_claim(db, claim=claim)

    db.expire_all()
    attempts = (
        db.query(EmailDeliveryAttempt)
        .filter(EmailDeliveryAttempt.delivery_id == claim.delivery_id)
        .all()
    )
    stored = [recipient.error, queued.email_log.error, *(a.error_message for a in attempts)]
    for text in stored:
        _assert_safe(text, Category.INVALID_REQUEST)
    assert [a.error_type for a in attempts] == ["validation_error"]
    assert [a.provider_http_status for a in attempts] == [422]


@pytest.mark.asyncio
async def test_platform_campaign_counts_a_suppressed_recipient_by_flag(
    authed_client, db, test_user, test_org, monkeypatch
):
    from app.services import (
        campaign_suppression_service,
        platform_email_service,
        system_email_template_service,
    )

    test_user.is_platform_admin = True
    db.commit()
    monkeypatch.setattr(platform_email_service, "platform_sender_configured", lambda: True)
    campaign_suppression_service.add_to_suppression(db, test_org.id, test_user.email, "bounced")
    tpl = system_email_template_service.ensure_system_template(
        db, system_key=system_email_template_service.ORG_INVITE_SYSTEM_KEY
    )
    tpl.from_email = "Invites <invites@surrogacyforce.com>"
    db.commit()

    res = await authed_client.post(
        "/platform/email/system-templates/org_invite/campaign",
        json={
            "campaign_occurrence_id": str(uuid4()),
            "targets": [{"org_id": str(test_org.id), "user_ids": [str(test_user.id)]}],
        },
    )

    assert res.status_code == 200, res.text
    data = res.json()
    assert data["suppressed"] == 1
    assert data["failed"] == 0
    assert data["queued"] == 0


def test_platform_suppressed_result_carries_the_flag(db, test_org, test_user, monkeypatch):
    from app.services import campaign_suppression_service, platform_email_service

    monkeypatch.setattr(platform_email_service, "platform_sender_configured", lambda: True)
    campaign_suppression_service.add_to_suppression(db, test_org.id, test_user.email, "bounced")

    result = platform_email_service.queue_email_logged(
        db=db,
        org_id=test_org.id,
        to_email=test_user.email,
        subject="Subject",
        from_email="Invites <invites@surrogacyforce.com>",
        html="<p>Body</p>",
    )

    assert result["success"] is False
    assert result["suppressed"] is True


def _google_refresh_error(monkeypatch) -> None:
    import google.auth
    from google.auth import exceptions as google_auth_exceptions

    from app.services import scan_dispatch_service

    class _Credentials:
        token = None

        def refresh(self, _request):
            raise google_auth_exceptions.RefreshError(
                "invalid_grant: Bad Request",
                {"error": "invalid_grant", "error_description": BODY_MARKER},
            )

    monkeypatch.setattr(scan_dispatch_service, "remote_scan_dispatch_configured", lambda: True)
    monkeypatch.setattr(google.auth, "default", lambda scopes=None: (_Credentials(), None))


@pytest.mark.parametrize("resource", ["attachment", "form_submission_file"])
def test_scan_dispatch_auth_failure_stores_the_sentence(db, test_org, monkeypatch, resource):
    from google.auth import exceptions as google_auth_exceptions

    from app.services import attachment_service, form_submission_service, scan_dispatch_service

    _google_refresh_error(monkeypatch)
    with pytest.raises(google_auth_exceptions.RefreshError) as raised:
        scan_dispatch_service._access_token()
    assert BODY_MARKER in str(raised.value)  # the raw error really holds the token response

    resource_id = uuid4()
    if resource == "attachment":
        dispatched = attachment_service.dispatch_attachment_scan_if_needed(
            db, test_org.id, resource_id
        )
        job_type, key = JobType.ATTACHMENT_SCAN, "attachment_id"
    else:
        dispatched = form_submission_service.dispatch_submission_file_scan_if_needed(
            db, test_org.id, resource_id
        )
        job_type, key = JobType.FORM_SUBMISSION_FILE_SCAN, "submission_file_id"

    assert dispatched is False
    job = (
        db.query(Job)
        .filter(Job.organization_id == test_org.id, Job.job_type == job_type.value)
        .all()
    )
    job = next(j for j in job if (j.payload or {}).get(key) == str(resource_id))
    _assert_safe(job.last_error, Category.AUTHORIZATION)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("body", "expected"),
    [
        (
            {
                "error": {
                    "code": 403,
                    "message": f"Request had insufficient scopes {BODY_MARKER}",
                    "errors": [{"reason": "insufficientPermissions", "message": BODY_MARKER}],
                }
            },
            "insufficientPermissions",
        ),
        ({"error": {"code": 403, "message": BODY_MARKER}}, "http_403"),
        (
            {
                "error": {
                    "message": BODY_MARKER,
                    "errors": [{"reason": f"bad reason {BODY_MARKER}"}],
                }
            },
            "http_403",
        ),
    ],
)
async def test_google_tasks_status_returns_no_google_message(
    authed_client, monkeypatch, body, expected
):
    from app.services import google_tasks_sync_service, oauth_service

    real_client = httpx.AsyncClient

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json=body)

    async def _token(*_args, **_kwargs):
        return "google-token"

    monkeypatch.setattr(
        oauth_service,
        "get_user_integration",
        lambda *_a, **_k: SimpleNamespace(
            account_email="person@example.com", token_expires_at=None, updated_at=None
        ),
    )
    monkeypatch.setattr(oauth_service, "get_access_token_async", _token)
    monkeypatch.setattr(
        google_tasks_sync_service.httpx,
        "AsyncClient",
        lambda *a, **k: real_client(*a, transport=httpx.MockTransport(handler), **k),
    )

    res = await authed_client.get("/integrations/google-calendar/status")

    assert res.status_code == 200, res.text
    assert BODY_MARKER not in res.text
    data = res.json()
    assert data["tasks_accessible"] is False
    assert data["tasks_error"] == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/ai/parse-schedule", "/ai/parse-schedule/stream"])
async def test_parse_schedule_warning_carries_the_sentence(
    authed_client, db, test_org, test_user, default_stage, genai_error_transport, path
):
    _enable_ai(db, test_org.id, test_user.id)
    surrogate = Surrogate(
        id=uuid4(),
        surrogate_number=f"S{uuid4().int % 90000 + 10000:05d}",
        organization_id=test_org.id,
        stage_id=default_stage.id,
        status_label="new_unread",
        source="manual",
        owner_type="user",
        owner_id=test_user.id,
        full_name="Test Candidate",
        email="candidate@test.com",
        email_hash=uuid4().hex,
    )
    db.add(surrogate)
    db.commit()

    response = await authed_client.post(
        path, json={"text": "Call tomorrow at 10", "surrogate_id": str(surrogate.id)}
    )

    assert response.status_code == 200, response.text
    assert len(genai_error_transport) == 1
    assert BODY_MARKER not in response.text
    assert f"Parsing error: {SENTENCES[Category.INVALID_REQUEST]}" in response.text


def _wrapped_twice() -> RuntimeError:
    """A real httpx 503 wrapped twice with raise ... from (both links set each time)."""
    provider = _client_error(503)
    try:
        try:
            try:
                raise provider
            except httpx.HTTPStatusError as exc:
                raise ValueError(f"inner: {exc}") from exc
        except ValueError as inner:
            raise RuntimeError(f"outer: {inner}") from inner
    except RuntimeError as outer:
        assert outer.__cause__ is outer.__context__
        assert URL_MARKER in str(outer)
        return outer
    raise AssertionError("the wrap did not raise")


def test_two_level_wrap_of_a_provider_error_stores_the_sentence():
    text = safe_error_text(_wrapped_twice())

    _assert_safe(text, Category.UNAVAILABLE)
    assert "(HTTPStatusError status=503)" in text


def test_two_level_wrap_of_a_provider_error_is_stripped_from_log_records(monkeypatch):
    import logging

    from app.core import safe_errors

    exc = _wrapped_twice()
    saved_factory = logging.getLogRecordFactory()
    monkeypatch.setattr(safe_errors, "_GUARD_INSTALLED", False)
    try:
        safe_errors.install_client_exception_log_guard()
        record = logging.getLogger("provider-error-test").makeRecord(
            "provider-error-test",
            logging.ERROR,
            __file__,
            1,
            "Sync failed",
            (),
            (type(exc), exc, exc.__traceback__),
        )
    finally:
        logging.setLogRecordFactory(saved_factory)

    assert record.exc_info is None
    text = logging.Formatter().format(record)
    assert URL_MARKER not in text
    assert BODY_MARKER not in text
    assert "HTTPStatusError status=503" in text


def test_exception_chain_walk_is_bounded():
    from app.core import safe_errors

    head = ValueError("0")
    current = head
    for index in range(1, 200):
        nxt = ValueError(str(index))
        current.__cause__ = nxt
        current = nxt
    current.__context__ = head  # a cycle back to the start

    assert len(list(safe_errors._exception_chain(head))) == safe_errors._MAX_CHAIN_ITEMS
