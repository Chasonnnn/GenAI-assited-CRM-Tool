"""What Sentry events, breadcrumbs and spans send, proven through the real SDK.

Each test runs the installed sentry-sdk with the app's options and a capturing
transport, then searches the serialized envelopes. Proven here:

- Events: no query string, request body, cookie, Authorization, X-Forwarded-For,
  Referer, email header or frame locals. `request.url` and the `route` log
  extra carry the route template, not a public token. `user_id` and `org_id`
  UUIDs stay.
- Breadcrumbs: no query string in httpx log lines or HTTP breadcrumb data, no
  client IP in Redis key text, no email in log extras, no uvicorn access lines.
- Spans: the inbound span's `url.full` and `url.path` carry the route
  template; no query string, path token or Referer in any span.
- Provider key text, whole or masked (OpenAI 401 "sk-proj-****abcd"), never
  reaches an event value or message.
- An IPv6 address between colon delimiters in a Redis key is masked.
- The hooks never raise: a scrubbing failure drops the field.
"""

import json
import logging
from uuid import UUID

import httpx
import pytest
import redis
import sentry_sdk
from fastapi import FastAPI, Request
from sentry_sdk.transport import Transport

from app import main
from app.core import sentry as app_sentry
from app.core.sentry import SENTRY_MAX_VALUE_LENGTH, sentry_options
from app.core.structured_logging import build_log_context

EMAIL = "private.person@example.com"
PHONE = "+15555550142"
BEARER = "private-bearer-credential"
SESSION = "private-session-cookie"
BODY_TEXT = "private message body text"
FORWARDED = "203.0.113.77"
PATH_TOKEN = "pathtoken0123456789abcdef"
QUERY_TOKEN = "querytokensecret"
OUTBOUND_TOKEN = "outboundpathtoken777"
REFERER_QUERY = "referer-query-private"
CLIENT_IP = "198.51.100.23"
CLIENT_IPV6 = "2001:db8::42"
USER_ID = "11111111-2222-3333-4444-555555555555"
ORG_ID = "66666666-7777-8888-9999-000000000000"


class _CapturingTransport(Transport):
    def __init__(self, options=None):
        super().__init__(options)
        self.envelopes = []

    def capture_envelope(self, envelope):
        self.envelopes.append(envelope)


@pytest.fixture
def sentry_capture():
    transport = _CapturingTransport()
    options = sentry_options("https://public@o0.ingest.sentry.io/0", "test")
    sentry_sdk.init(**{**options, "transport": transport, "traces_sample_rate": 1.0})
    try:
        yield transport
    finally:
        sentry_sdk.get_client().close()
        sentry_sdk.get_global_scope().set_client(None)


def _payload(transport):
    sentry_sdk.flush()
    return b"".join(envelope.serialize() for envelope in transport.envelopes)


def _events(transport):
    return [
        item.payload.json
        for envelope in transport.envelopes
        for item in envelope.items
        if item.type == "event"
    ]


@pytest.mark.asyncio
async def test_request_error_event_and_spans_exclude_private_request_data(sentry_capture):
    app = FastAPI()

    @app.post("/contacts/{contact_id}")
    async def update_contact(contact_id: str, request: Request):
        await request.json()
        logging.getLogger("app.test").info("contact update received")
        raise RuntimeError("contact update failed")

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app, raise_app_exceptions=False), base_url="http://test"
    ) as client:
        response = await client.post(
            "/contacts/42",
            params={"email": EMAIL, "phone": PHONE},
            content=json.dumps({"email": EMAIL, "phone": PHONE, "body": BODY_TEXT}),
            headers={
                "authorization": f"Bearer {BEARER}",
                "cookie": f"crm_session={SESSION}",
                "content-type": "application/json",
                "x-forwarded-for": FORWARDED,
                "x-contact-email": EMAIL,
            },
        )
    assert response.status_code == 500

    payload = _payload(sentry_capture)
    events = _events(sentry_capture)
    assert [event["exception"]["values"][-1]["value"] for event in events] == [
        "contact update failed"
    ]
    assert events[0]["request"]["method"] == "POST"
    for secret in (EMAIL, PHONE, BEARER, SESSION, BODY_TEXT, FORWARDED, "private.person"):
        assert secret.encode() not in payload
    for frame in events[0]["exception"]["values"][-1]["stacktrace"]["frames"]:
        assert "vars" not in frame
    assert "user" not in events[0]


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def test_long_strings_are_truncated_at_the_explicit_limit(sentry_capture):
    with sentry_sdk.new_scope() as scope:
        scope.set_extra("long_value", "x" * (SENTRY_MAX_VALUE_LENGTH + 500))
        sentry_sdk.capture_message("long value report")
    sentry_sdk.flush()
    [event] = _events(sentry_capture)
    long_values = [value for value in _strings(event) if value.startswith("xxxxxxxx")]
    assert long_values
    assert all(len(value) <= SENTRY_MAX_VALUE_LENGTH for value in long_values)


def test_error_logs_become_events_without_stack_locals(sentry_capture):
    def failing():
        local_email = EMAIL  # noqa: F841
        raise ValueError("lookup failed")

    try:
        failing()
    except ValueError:
        logging.getLogger("app.test").exception("lookup step failed")
    sentry_sdk.flush()
    events = _events(sentry_capture)
    assert [event["logentry"]["message"] for event in events] == ["lookup step failed"]
    assert EMAIL.encode() not in _payload(sentry_capture)


def _items(transport, item_type):
    sentry_sdk.flush()
    return [
        item.payload.json
        for envelope in transport.envelopes
        for item in envelope.items
        if item.type == item_type
    ]


def _token_app(on_request):
    """A public token route behind middleware that logs like app.main does."""
    app = FastAPI()

    @app.get("/unsubscribe/{token}")
    async def unsubscribe(token: str, request: Request):
        on_request()
        raise RuntimeError("unsubscribe failed")

    @app.middleware("http")
    async def error_logging(request, call_next):
        try:
            return await call_next(request)
        except Exception:
            context = build_log_context(
                user_id=USER_ID,
                org_id=ORG_ID,
                route=main._route_template(request),
                method=request.method,
            )
            logging.exception("Unhandled exception", extra=context)
            raise

    return app


async def _call_token_route(app):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app, raise_app_exceptions=False), base_url="http://test"
    ) as client:
        response = await client.get(
            f"/unsubscribe/{PATH_TOKEN}",
            params={"t": QUERY_TOKEN},
            headers={"referer": f"https://app.test/surrogates?search={REFERER_QUERY}"},
        )
    assert response.status_code == 500


def _outbound_and_redis_calls():
    def respond(request):
        return httpx.Response(200, json={"ok": True})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        client.get(
            f"https://graph.example.test/v1/{OUTBOUND_TOKEN}/me",
            params={"access_token": QUERY_TOKEN, "email": EMAIL},
        )
    for address in (CLIENT_IP, CLIENT_IPV6):
        connection = redis.Redis(host="127.0.0.1", port=1, socket_connect_timeout=0.2, retry=None)
        with pytest.raises(redis.RedisError):
            connection.get(f"LIMITS:LIMITER/{address}/unsubscribe")
    logging.getLogger("app.test").info("lookup for contact", extra={"contact": EMAIL})
    logging.getLogger("uvicorn.access").info(
        '%s - "%s %s HTTP/%s" %d',
        f"{CLIENT_IP}:5000",
        "GET",
        f"/unsubscribe/{PATH_TOKEN}?t={QUERY_TOKEN}",
        "1.1",
        500,
    )


@pytest.mark.asyncio
async def test_event_request_and_log_extras_carry_route_template_only(sentry_capture):
    await _call_token_route(_token_app(lambda: None))

    payload = _payload(sentry_capture)
    [event] = _events(sentry_capture)
    assert event["request"]["url"] == "http://test/unsubscribe/{token}"
    assert "referer" not in {name.lower() for name in event["request"].get("headers", {})}
    assert event["extra"]["route"] == "/unsubscribe/{token}"
    assert UUID(event["extra"]["user_id"]) == UUID(USER_ID)
    assert UUID(event["extra"]["org_id"]) == UUID(ORG_ID)
    for secret in (PATH_TOKEN, QUERY_TOKEN, REFERER_QUERY):
        assert secret.encode() not in payload


@pytest.mark.asyncio
async def test_breadcrumbs_carry_no_query_string_client_ip_email_or_access_line(
    sentry_capture, caplog
):
    caplog.set_level(logging.INFO)
    # Production quiets httpx; INFO here proves the hook on its request lines.
    caplog.set_level(logging.INFO, logger="httpx")
    await _call_token_route(_token_app(_outbound_and_redis_calls))

    payload = _payload(sentry_capture)
    [event] = _events(sentry_capture)
    crumbs = event["breadcrumbs"]["values"]
    categories = {crumb.get("category") for crumb in crumbs}
    assert {"httpx", "redis", "app.test"} <= categories
    assert "uvicorn.access" not in categories
    httpx_lines = [crumb["message"] for crumb in crumbs if crumb.get("category") == "httpx"]
    assert httpx_lines == [
        'HTTP Request: GET https://graph.example.test/v1/{id}/me?[Filtered] "HTTP/1.1 200 OK"'
    ]
    for secret in (QUERY_TOKEN, CLIENT_IP, CLIENT_IPV6, EMAIL, "private.person", PATH_TOKEN):
        assert secret.encode() not in payload


@pytest.mark.asyncio
async def test_spans_carry_route_template_without_query_token_or_referer(sentry_capture, caplog):
    caplog.set_level(logging.INFO)
    # Production quiets httpx; INFO here proves the hook on its request lines.
    caplog.set_level(logging.INFO, logger="httpx")
    await _call_token_route(_token_app(_outbound_and_redis_calls))

    payload = _payload(sentry_capture)
    spans = [span for batch in _items(sentry_capture, "span") for span in batch["items"]]
    [inbound] = [span for span in spans if span["is_segment"]]
    attributes = {key: value["value"] for key, value in inbound["attributes"].items()}
    assert inbound["name"] == "/unsubscribe/{token}"
    assert attributes["url.full"] == "http://test/unsubscribe/{token}"
    assert attributes["url.path"] == "/unsubscribe/{token}"
    assert not any(key.startswith("http.request.header.referer") for key in attributes)
    outbound = [span["name"] for span in spans if span["name"].startswith("GET https://")]
    assert outbound == ["GET https://graph.example.test/v1/{id}/me"]
    for secret in (PATH_TOKEN, QUERY_TOKEN, OUTBOUND_TOKEN, REFERER_QUERY, CLIENT_IP, EMAIL):
        assert secret.encode() not in payload


def test_hooks_drop_fields_instead_of_raising(monkeypatch):
    def fail(text):
        raise ValueError("scrubber failure")

    monkeypatch.setattr(app_sentry, "_scrub_text", fail)
    event = {
        "request": {"url": f"http://test/unsubscribe/{PATH_TOKEN}", "headers": {"accept": "x"}},
        "transaction": "/unsubscribe/{token}",
        "transaction_info": {"source": "route"},
        "extra": {"route": f"/unsubscribe/{PATH_TOKEN}", "attempt": 2},
        "level": "error",
    }
    scrubbed = app_sentry.before_send(event, {})
    assert scrubbed["request"]["url"] == "http://test/unsubscribe/{token}"
    assert scrubbed["extra"] == {"attempt": 2}
    assert "transaction" not in scrubbed
    crumb = {"category": "httpx", "message": f"GET /x?t={QUERY_TOKEN}"}
    assert app_sentry.before_breadcrumb(crumb, {}) == {}
    span = app_sentry.before_send_span(
        {"name": f"GET /x?t={QUERY_TOKEN}", "attributes": {"url.full": "https://x/?t=1"}}, {}
    )
    assert span == {"name": "[Filtered]", "attributes": {}}


OPENAI_KEY = "sk-proj-privateprobekeyQZ7W"
MASKED_KEY_TAIL = "QZ7W"
COLON_IPV6 = ("2001:db8::7", "2001:db8:85a3:0:0:8a2e:370:7334")


@pytest.mark.asyncio
async def test_provider_key_fragments_stay_out_of_events(sentry_capture):
    import httpx2
    from fastapi import HTTPException
    from openai import AsyncOpenAI

    def openai_401(request):
        message = (
            f"Incorrect API key provided: sk-proj-****{MASKED_KEY_TAIL}. You can find your "
            "API key at https://platform.openai.com/account/api-keys."
        )
        return httpx2.Response(401, json={"error": {"message": message, "code": "invalid_api_key"}})

    app = FastAPI()

    @app.post("/ai/studio/generate")
    async def generate():
        try:
            async with AsyncOpenAI(
                api_key=OPENAI_KEY,
                http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(openai_401)),
                max_retries=0,
            ) as client:
                await client.responses.create(model="gpt-test", input="prompt")
        except Exception as exc:
            logging.getLogger("app.test").error(f"OpenAI generation failed: {exc}")
            raise HTTPException(status_code=502, detail="OpenAI generation failed") from exc

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app, raise_app_exceptions=False), base_url="http://test"
    ) as client:
        response = await client.post("/ai/studio/generate")
    assert response.status_code == 502

    payload = _payload(sentry_capture)
    events = _events(sentry_capture)
    values = [
        value["value"] for event in events for value in event.get("exception", {}).get("values", [])
    ]
    messages = [event.get("logentry", {}).get("formatted", "") for event in events]
    assert any("Incorrect API key provided: [key]." in text for text in values + messages)
    for secret in (OPENAI_KEY, MASKED_KEY_TAIL, "sk-proj"):
        assert secret.encode() not in payload


def test_ipv6_between_colon_delimiters_is_masked_in_redis_breadcrumbs_and_spans(sentry_capture):
    with sentry_sdk.start_span(name="redis probe"):
        for address in COLON_IPV6:
            connection = redis.Redis(
                host="127.0.0.1", port=1, socket_connect_timeout=0.2, retry=None
            )
            with pytest.raises(redis.RedisError):
                connection.get(f"ratelimit:{address}:login")
        sentry_sdk.capture_message("redis probe done")

    payload = _payload(sentry_capture)
    [event] = _events(sentry_capture)
    redis_crumbs = [c for c in event["breadcrumbs"]["values"] if c.get("category") == "redis"]
    assert len(redis_crumbs) == 2
    assert all("ratelimit:[ip]:login" in json.dumps(crumb) for crumb in redis_crumbs)
    for address in COLON_IPV6:
        assert address.encode() not in payload
