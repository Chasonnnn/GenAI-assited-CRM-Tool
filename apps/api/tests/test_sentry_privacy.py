"""Sentry events and spans carry no PII, bodies, credentials or tokens."""

import json
import logging

import httpx
import pytest
import sentry_sdk
from fastapi import FastAPI, Request
from sentry_sdk.transport import Transport

from app.core.sentry import SENTRY_MAX_VALUE_LENGTH, sentry_options

EMAIL = "private.person@example.com"
PHONE = "+15555550142"
BEARER = "private-bearer-credential"
SESSION = "private-session-cookie"
BODY_TEXT = "private message body text"
FORWARDED = "203.0.113.77"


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
