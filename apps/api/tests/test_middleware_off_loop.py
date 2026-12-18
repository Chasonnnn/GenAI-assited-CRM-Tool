"""Request middleware keeps blocking database and RPC work off the event loop.

With one uvicorn process per container, a blocking call in middleware stalls every
request on the instance, including the liveness probe.
"""

from __future__ import annotations

import asyncio
import threading
import uuid
from types import SimpleNamespace

import pytest
from starlette.requests import Request
from starlette.responses import Response

from app import main
from app.core.request_audit_context import (
    explicit_event_emitted,
    mark_explicit_event_emitted,
)

pytestmark = pytest.mark.asyncio


def _mutation_request() -> Request:
    request = Request({"type": "http", "method": "POST", "path": "/queues", "headers": []})
    request.state.user_session = SimpleNamespace(org_id=uuid.uuid4(), user_id=uuid.uuid4())
    return request


async def test_fallback_audit_wait_does_not_block_the_event_loop(monkeypatch):
    release = threading.Event()
    calls: list[tuple[int, int | None, bool]] = []

    def emit(_request, status_code):
        # Stands in for a pool checkout that waits; only a free loop can release it.
        calls.append((threading.get_ident(), status_code, release.wait(timeout=2)))

    async def release_soon():
        await asyncio.sleep(0.01)
        release.set()

    async def handler(_request):
        return Response(status_code=201)

    monkeypatch.setattr(main, "_emit_mutation_fallback_audit", emit)
    release_task = asyncio.create_task(release_soon())
    try:
        response = await main.mutation_audit_fallback_middleware(_mutation_request(), handler)
    finally:
        await release_task

    assert response.status_code == 201
    [(thread, status_code, released)] = calls
    assert thread != threading.get_ident()
    assert status_code == 201
    assert released is True


async def test_fallback_audit_in_the_threadpool_sees_explicit_events(monkeypatch):
    seen: list[bool] = []
    monkeypatch.setattr(
        main,
        "_emit_mutation_fallback_audit",
        lambda _request, _status: seen.append(explicit_event_emitted()),
    )

    async def handler(_request):
        mark_explicit_event_emitted()
        return Response(status_code=200)

    await main.mutation_audit_fallback_middleware(_mutation_request(), handler)

    assert seen == [True]


async def test_fallback_audit_keeps_the_status_of_a_failed_request(monkeypatch):
    statuses: list[int | None] = []
    monkeypatch.setattr(
        main, "_emit_mutation_fallback_audit", lambda _request, status: statuses.append(status)
    )

    async def handler(_request):
        raise RuntimeError("synthetic failure")

    with pytest.raises(RuntimeError, match="synthetic failure"):
        await main.mutation_audit_fallback_middleware(_mutation_request(), handler)

    assert statuses == [500]


async def test_error_reporting_runs_off_the_loop_and_keeps_the_traceback(monkeypatch):
    reports: list[tuple[int, str | None]] = []

    def report(_reporter, _request):
        import sys

        exc = sys.exc_info()[1]
        reports.append((threading.get_ident(), str(exc) if exc else None))

    monkeypatch.setattr(main, "report_exception", report)
    monkeypatch.setattr(main, "_record_api_error_alert", lambda *_args, **_kwargs: None)

    async def handler(_request):
        raise RuntimeError("synthetic failure")

    request = Request({"type": "http", "method": "GET", "path": "/x", "headers": []})
    with pytest.raises(RuntimeError, match="synthetic failure") as raised:
        await main.gcp_error_reporting_middleware(request, handler)

    assert reports == [(reports[0][0], "synthetic failure")]
    assert reports[0][0] != threading.get_ident()
    frames = []
    tb = raised.value.__traceback__
    while tb is not None:
        frames.append(tb.tb_frame.f_code.co_name)
        tb = tb.tb_next
    assert "_report" not in frames
