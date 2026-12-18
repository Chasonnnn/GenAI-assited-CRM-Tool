"""Provider and HTTP client failures reach logs as class, status and code only.

Each test runs a real client (httpx, httpx2 under google-genai) over a local
transport whose error response holds a marker in the request URL or the
response body. No log record may carry the marker in its message, its
arguments, or its traceback text.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import httpx
import httpx2
import pytest
from google import genai
from google.genai import types
from pydantic import SecretStr

from app.core.safe_errors import exception_summary
from app.db.models import AISettings
from app.services import ai_provider, ai_settings_service, transcription_service

BODY_MARKER = "provider-body-marker-7f3a"
URL_MARKER = "url-secret-marker-91c2"
URL_LOGGERS = ("httpx", "httpx2", "httpcore", "httpcore2")


def _capture(caplog) -> None:
    # Production keeps the URL-logging client loggers at WARNING (gcp_monitoring).
    caplog.set_level(logging.DEBUG)
    for name in URL_LOGGERS:
        caplog.set_level(logging.WARNING, logger=name)


def _assert_no_marker(caplog, *markers: str) -> None:
    formatter = logging.Formatter("%(name)s %(levelname)s %(message)s")
    assert caplog.records, "the failure path logged nothing"
    for record in caplog.records:
        rendered = "\n".join(
            [
                formatter.format(record),
                repr(record.args),
                record.exc_text or "",
                formatter.formatException(record.exc_info) if record.exc_info else "",
            ]
        )
        for marker in markers:
            assert marker not in rendered, (record.name, record.levelname, rendered)


def _genai_error_body(status: int = 400) -> dict:
    return {
        "error": {
            "code": status,
            "message": f"Request echo: {BODY_MARKER}",
            "status": "INVALID_ARGUMENT",
        }
    }


@pytest.fixture
def genai_error_transport(monkeypatch):
    """Route every google-genai client the app builds to a local erroring transport."""
    seen: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(400, json=_genai_error_body())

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


def test_exception_summary_keeps_class_status_and_code_only():
    request = httpx.Request("GET", f"https://graph.test/debug_token?access_token={URL_MARKER}")
    response = httpx.Response(400, request=request, text=BODY_MARKER)
    with pytest.raises(httpx.HTTPStatusError) as raised:
        response.raise_for_status()
    from google.genai import errors as genai_errors
    from twilio.base.exceptions import TwilioRestException

    cases = {
        raised.value: "HTTPStatusError status=400",
        httpx.ConnectError(URL_MARKER): "ConnectError",
        genai_errors.ClientError(400, _genai_error_body()): (
            "ClientError status=400 code=INVALID_ARGUMENT"
        ),
        genai_errors.ServerError(502, f"<html>{BODY_MARKER}</html>"): "ServerError status=502",
        TwilioRestException(400, f"https://api.twilio.test/{URL_MARKER}", BODY_MARKER, 21211): (
            "TwilioRestException status=400 code=21211"
        ),
        ValueError(BODY_MARKER): "ValueError",
    }
    for exc, expected in cases.items():
        assert exception_summary(exc) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["gemini", "vertex_api_key"])
async def test_genai_validate_key_logs_no_provider_body(caplog, genai_error_transport, mode):
    _capture(caplog)
    if mode == "gemini":
        provider = ai_provider.GeminiProvider("synthetic-key")
    else:
        provider = ai_provider.VertexAPIKeyProvider(ai_provider.VertexAPIKeyConfig("synthetic-key"))

    assert await provider.validate_key() is False

    assert len(genai_error_transport) == 1
    _assert_no_marker(caplog, BODY_MARKER)
    assert any("status=400 code=INVALID_ARGUMENT" in r.getMessage() for r in caplog.records)


@pytest.mark.asyncio
async def test_vertex_wif_validate_key_logs_no_url_or_body(caplog, monkeypatch):
    _capture(caplog)
    from app.services import wif_oidc_service

    monkeypatch.setattr(wif_oidc_service, "create_subject_token", lambda **_kwargs: "subject")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "sts.googleapis.com":
            return httpx.Response(200, json={"access_token": "sts-token"})
        return httpx.Response(403, json={"error": {"message": BODY_MARKER}})

    real_client = httpx.Client

    def make_client(*args, **kwargs):
        return real_client(*args, transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(ai_provider.httpx, "Client", make_client)
    provider = ai_provider.VertexWIFProvider(
        ai_provider.VertexWIFConfig(
            "synthetic-project", "us", "audience", f"{URL_MARKER}@test.iam", uuid4()
        )
    )

    assert await provider.validate_key() is False

    _assert_no_marker(caplog, URL_MARKER, BODY_MARKER)
    assert any("HTTPStatusError status=403" in r.getMessage() for r in caplog.records)


@pytest.mark.asyncio
async def test_transcription_provider_error_logs_no_provider_body(caplog, genai_error_transport):
    _capture(caplog)
    provider = ai_provider.GeminiProvider("synthetic-key")

    with pytest.raises(transcription_service.TranscriptionError) as raised:
        await transcription_service._transcribe_with_provider(
            provider, b"audio", "audio/wav", "en", None, "gemini-3.8-flash"
        )

    assert str(raised.value) == "Transcription failed: provider error"
    _assert_no_marker(caplog, BODY_MARKER)


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/ai/chat", "/ai/chat/stream"])
async def test_ai_chat_provider_error_logs_no_provider_body(
    authed_client, db, test_org, test_user, caplog, genai_error_transport, path
):
    _enable_ai(db, test_org.id, test_user.id)
    _capture(caplog)

    response = await authed_client.post(path, json={"message": "Hi"})

    assert response.status_code == 200
    assert len(genai_error_transport) == 1
    _assert_no_marker(caplog, BODY_MARKER)
    assert any(
        "AI provider error: ClientError status=400" in r.getMessage() for r in caplog.records
    )


def test_ai_email_template_provider_error_logs_no_provider_body(
    db, test_org, test_user, caplog, genai_error_transport
):
    _enable_ai(db, test_org.id, test_user.id)
    _capture(caplog)
    from app.services import ai_email_template_service

    result = ai_email_template_service.generate_email_template(
        db=db, org_id=test_org.id, user_id=test_user.id, description="Draft a follow-up email"
    )

    assert result.success is False
    assert len(genai_error_transport) == 1
    _assert_no_marker(caplog, BODY_MARKER)


def test_ai_workflow_provider_error_logs_no_provider_body(
    db, test_org, test_user, caplog, genai_error_transport
):
    _enable_ai(db, test_org.id, test_user.id)
    _capture(caplog)
    from app.services import ai_workflow_service

    result = ai_workflow_service.generate_workflow(
        db=db, org_id=test_org.id, user_id=test_user.id, description="Create a workflow"
    )

    assert result.success is False
    assert len(genai_error_transport) == 1
    _assert_no_marker(caplog, BODY_MARKER)


@pytest.mark.asyncio
async def test_meta_oauth_callback_failure_logs_no_app_secret_or_code(
    authed_client, caplog, monkeypatch
):
    from app.core.config import settings
    from app.services import meta_oauth_service

    monkeypatch.setattr(settings, "META_APP_ID", "test-meta-app-id")
    monkeypatch.setattr(settings, "META_APP_SECRET", SecretStr(URL_MARKER))
    monkeypatch.setattr(
        settings,
        "META_OAUTH_REDIRECT_URI",
        "https://test/integrations/meta/callback",
        raising=False,
    )
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        body = {"error": {"message": BODY_MARKER, "type": "OAuthException", "code": 100}}
        return httpx.Response(400, json=body)

    real_client = httpx.AsyncClient

    def make_client(*args, **kwargs):
        return real_client(*args, transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(meta_oauth_service.httpx, "AsyncClient", make_client)
    connect = await authed_client.get("/integrations/meta/connect")
    state = parse_qs(urlparse(connect.json()["auth_url"]).query)["state"][0]
    _capture(caplog)

    callback = await authed_client.get(
        "/integrations/meta/callback",
        params={"code": f"code-{URL_MARKER}", "state": state},
        follow_redirects=False,
    )

    assert callback.status_code == 302
    assert "error=oauth_failed" in callback.headers["location"]
    assert URL_MARKER in str(seen[0].url)  # the secret really was in the failing URL
    _assert_no_marker(caplog, URL_MARKER, BODY_MARKER)
    assert any("MetaOAuthProviderError status=400" in r.getMessage() for r in caplog.records)


def _client_error_with_url_marker() -> httpx.HTTPStatusError:
    request = httpx.Request("GET", f"https://graph.test/debug_token?access_token={URL_MARKER}")
    response = httpx.Response(400, request=request, text=BODY_MARKER)
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        return exc
    raise AssertionError("raise_for_status did not raise")


def test_uncaught_client_exceptions_reach_logs_without_their_text(caplog):
    """Catch-all logs (uvicorn, the unhandled-exception middleware) get frames, not text."""
    from fastapi import HTTPException

    from app.core import gcp_monitoring

    gcp_monitoring.setup_gcp_monitoring("api")
    _capture(caplog)
    client_error = _client_error_with_url_marker()
    logging.getLogger("uvicorn.error").error("Exception in ASGI application", exc_info=client_error)
    try:
        try:
            raise client_error
        except httpx.HTTPStatusError as exc:
            raise HTTPException(status_code=502, detail="Zoom API error.") from exc
    except HTTPException:
        logging.exception("Unhandled HTTPException")
    try:
        raise ValueError("internal-bug-detail")
    except ValueError:
        logging.exception("Unhandled exception")

    _assert_no_marker(caplog, URL_MARKER, BODY_MARKER)
    asgi, chained, internal = caplog.records
    assert asgi.exc_info is None and "HTTPStatusError status=400" in asgi.getMessage()
    assert "Traceback (most recent call last)" in asgi.getMessage()
    assert chained.exc_info is None
    assert "Chained: HTTPStatusError status=400" in chained.getMessage()
    # Exceptions that do not come from an HTTP client keep their full traceback.
    assert internal.exc_info is not None and internal.exc_info[0] is ValueError


def test_error_reporting_gets_no_client_exception_text(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock

    from google.auth.credentials import AnonymousCredentials
    from google.cloud.error_reporting import Client
    from google.cloud.error_reporting._gapic import _ErrorReportingGapicApi

    from app.core import gcp_monitoring
    from app.core.protobuf_guard import apply_protobuf_json_depth_guard

    apply_protobuf_json_depth_guard()
    rpc = Mock()
    reporter = Client(project="test-project", credentials=AnonymousCredentials(), service="api")
    reporter._report_errors_api = _ErrorReportingGapicApi(rpc, "test-project")
    request = SimpleNamespace(
        method="GET",
        url=SimpleNamespace(path="/integrations/meta/callback"),
        headers={},
        state=SimpleNamespace(),
    )
    monkeypatch.setattr(gcp_monitoring, "_should_sample", lambda: True)

    try:
        raise _client_error_with_url_marker()
    except httpx.HTTPStatusError:
        gcp_monitoring.report_exception(reporter, request)

    event = rpc.report_error_event.call_args.kwargs["event"]
    assert URL_MARKER not in event.message and BODY_MARKER not in event.message
    assert event.message.startswith("Traceback (most recent call last)")
    assert "HTTPStatusError: HTTPStatusError status=400" in event.message
    assert event.context.http_request.url == "/integrations/meta/callback"
