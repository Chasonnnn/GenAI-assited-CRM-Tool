"""Webhook handlers run sync Session and verification work off the event loop.

With one uvicorn process per container, sync work on the event loop stalls every
request on the instance, including the liveness probe. Each probe below records
the thread that runs a handler step and compares it with the event-loop thread.
"""

from __future__ import annotations

import json
import threading
import time

import pytest
from fastapi import HTTPException
from pydantic import SecretStr
from starlette.datastructures import FormData

from app.core.config import settings
from app.services import meta_api, meta_page_service, resend_settings_service
from app.services.webhooks import meta as meta_webhooks
from app.services.webhooks import resend as resend_webhooks
from app.services.webhooks import twilio as twilio_webhooks
from app.services.webhooks import zoom as zoom_webhooks

pytestmark = pytest.mark.asyncio


class _ThreadProbe:
    def __init__(self, result=None, error: Exception | None = None) -> None:
        self.threads: list[int] = []
        self._result = result
        self._error = error

    def __call__(self, *_args, **_kwargs):
        self.threads.append(threading.get_ident())
        if self._error is not None:
            raise self._error
        return self._result

    def ran_off_loop(self, loop_thread: int) -> bool:
        return bool(self.threads) and loop_thread not in self.threads


async def test_resend_organization_webhook_looks_up_settings_off_the_loop(client, monkeypatch):
    probe = _ThreadProbe(result=None)
    monkeypatch.setattr(resend_settings_service, "get_settings_by_webhook_id", probe)

    response = await client.post(
        "/webhooks/resend/unknown-webhook", json={"type": "email.delivered", "data": {}}
    )

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert probe.ran_off_loop(threading.get_ident())


async def test_resend_platform_webhook_verifies_and_processes_off_the_loop(client, monkeypatch):
    monkeypatch.setattr(settings, "PLATFORM_RESEND_WEBHOOK_SECRET", SecretStr("whsec_dGVzdA=="))
    probe = _ThreadProbe(result=False)
    monkeypatch.setattr(resend_webhooks, "_verify_svix_signature", probe)

    response = await client.post(
        "/webhooks/resend/platform", json={"type": "email.delivered", "data": {}}
    )

    assert response.status_code == 401
    assert probe.ran_off_loop(threading.get_ident())


async def test_meta_webhook_verifies_and_enqueues_off_the_loop(client, monkeypatch):
    monkeypatch.setattr(settings, "META_TEST_MODE", False)
    probe = _ThreadProbe(result=False)
    monkeypatch.setattr(meta_api, "verify_signature", probe)

    response = await client.post(
        "/webhooks/meta",
        content=json.dumps({"object": "page", "entry": []}),
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": "sha256=bad"},
    )

    assert response.status_code == 403
    assert probe.ran_off_loop(threading.get_ident())


async def test_simulated_meta_webhook_queries_off_the_loop(client, monkeypatch):
    monkeypatch.setattr(settings, "META_TEST_MODE", True)
    monkeypatch.setattr(settings, "DEV_SECRET", SecretStr("simulate-secret"))
    probe = _ThreadProbe(result=None)
    monkeypatch.setattr(meta_page_service, "get_first_active_mapping", probe)
    assert meta_webhooks.meta_page_service is meta_page_service

    response = await client.post(
        "/webhooks/meta/simulate", headers={"X-Dev-Secret": "simulate-secret"}
    )

    assert response.status_code == 400
    assert probe.ran_off_loop(threading.get_ident())


async def test_zoom_webhook_verifies_and_records_off_the_loop(client, monkeypatch):
    monkeypatch.setattr(settings, "ZOOM_WEBHOOK_SECRET", SecretStr("zoom-secret"))
    probe = _ThreadProbe(result=False)
    monkeypatch.setattr(zoom_webhooks, "_verify_zoom_webhook_signature", probe)

    response = await client.post(
        "/webhooks/zoom",
        content=json.dumps({"event": "meeting.started", "payload": {"object": {"id": 1}}}),
        headers={
            "Content-Type": "application/json",
            "x-zm-request-timestamp": str(int(time.time())),
            "x-zm-signature": "v0=bad",
        },
    )

    assert response.status_code == 403
    assert probe.ran_off_loop(threading.get_ident())


@pytest.mark.parametrize("suffix", ["inbound", "status"])
async def test_twilio_webhook_uses_the_session_only_off_the_loop(client, monkeypatch, suffix):
    signing_key = twilio_webhooks._RouteSigningKey(webhook_id="wh_probe", auth_token="token")
    resolve = _ThreadProbe(result=(object(), signing_key))
    form_threads: list[int] = []

    async def accept(request, *, route, suffix):
        assert route is signing_key
        form_threads.append(threading.get_ident())
        return FormData({"AccountSid": "AC" + "1" * 32, "MessageSid": "SM" + "2" * 32})

    binding = _ThreadProbe(error=HTTPException(status_code=403, detail="Webhook route mismatch"))
    monkeypatch.setattr(twilio_webhooks, "_resolve_signed_route", resolve)
    monkeypatch.setattr(twilio_webhooks, "_validated_form", accept)
    monkeypatch.setattr(twilio_webhooks, "_assert_tenant_binding", binding)

    response = await client.post(f"/webhooks/twilio/wh_probe/{suffix}")

    loop_thread = threading.get_ident()
    assert response.status_code == 403
    assert resolve.ran_off_loop(loop_thread)
    assert form_threads == [loop_thread]
    assert binding.ran_off_loop(loop_thread)


async def test_twilio_webhook_keeps_unknown_route_before_signature_check(client):
    response = await client.post(
        "/webhooks/twilio/no-such-webhook/inbound", headers={"X-Twilio-Signature": "bad"}
    )

    assert response.status_code == 404
