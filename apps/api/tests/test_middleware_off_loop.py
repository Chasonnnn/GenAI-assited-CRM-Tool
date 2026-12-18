"""Request middleware keeps blocking database and RPC work off the event loop.

With one uvicorn process per container, a blocking call in middleware stalls every
request on the instance, including the liveness probe.
"""

from __future__ import annotations

import asyncio
import threading

import pytest
from fastapi import BackgroundTasks, FastAPI
from fastapi.responses import StreamingResponse
from httpx import ASGITransport, AsyncClient
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app import main
from app.core.request_audit_context import (
    explicit_event_emitted,
    mark_explicit_event_emitted,
)

pytestmark = pytest.mark.asyncio


def _audited_app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(main.MutationAuditFallbackMiddleware)
    return app


async def _post(app: FastAPI, path: str, *, raise_app_exceptions: bool = True):
    async with AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=raise_app_exceptions),
        base_url="https://test",
    ) as client:
        return await client.post(path)


async def test_fallback_audit_wait_does_not_block_the_event_loop(monkeypatch):
    release = threading.Event()
    calls: list[tuple[int, int | None, bool]] = []
    loop_thread = threading.get_ident()

    def emit(_request, status_code):
        # Stands in for a pool checkout that waits; only a free loop can release it.
        calls.append((threading.get_ident(), status_code, release.wait(timeout=2)))

    async def release_soon():
        await asyncio.sleep(0.01)
        release.set()

    monkeypatch.setattr(main, "_emit_mutation_fallback_audit", emit)
    app = _audited_app()

    @app.post("/created", status_code=201)
    async def created():
        return {}

    release_task = asyncio.create_task(release_soon())
    try:
        response = await _post(app, "/created")
    finally:
        await release_task

    assert response.status_code == 201
    [(thread, status_code, released)] = calls
    assert thread != loop_thread
    assert status_code == 201
    assert released is True


async def test_fallback_audit_runs_after_the_body_and_before_the_session_closes(monkeypatch):
    # The request Session is used by a streaming body and closed by a background task
    # (app/core/deps.py). The fallback write must use it strictly between the two.
    events: list[str] = []
    monkeypatch.setattr(
        main, "_emit_mutation_fallback_audit", lambda _request, _status: events.append("audit")
    )
    app = _audited_app()

    @app.post("/stream")
    async def stream(background_tasks: BackgroundTasks):
        background_tasks.add_task(lambda: events.append("session closed"))

        async def body():
            events.append("body started")
            yield b"a"
            await asyncio.sleep(0.01)
            yield b"b"
            events.append("body finished")

        return StreamingResponse(body())

    response = await _post(app, "/stream")

    assert response.text == "ab"
    assert events == ["body started", "body finished", "audit", "session closed"]


async def test_fallback_audit_sees_explicit_events_from_a_streaming_body(monkeypatch):
    seen: list[bool] = []
    monkeypatch.setattr(
        main,
        "_emit_mutation_fallback_audit",
        lambda _request, _status: seen.append(explicit_event_emitted()),
    )
    app = _audited_app()

    @app.post("/stream")
    async def stream():
        async def body():
            yield b"a"
            mark_explicit_event_emitted()

        return StreamingResponse(body())

    await _post(app, "/stream")

    assert seen == [True]


async def test_fallback_audit_keeps_the_status_of_a_failed_request(monkeypatch):
    statuses: list[int | None] = []
    monkeypatch.setattr(
        main, "_emit_mutation_fallback_audit", lambda _request, status: statuses.append(status)
    )
    app = _audited_app()

    @app.post("/fail")
    async def fail():
        raise RuntimeError("synthetic failure")

    response = await _post(app, "/fail", raise_app_exceptions=False)

    assert response.status_code == 500
    assert statuses == [500]


async def test_no_base_http_middleware_sits_inside_the_fallback_audit():
    # user_middleware[0] is the outermost layer. A BaseHTTPMiddleware inside the audit
    # middleware would forward the last body message before the handler's background
    # tasks wait, so the Session close could race the fallback write.
    classes = [middleware.cls for middleware in main.app.user_middleware]
    inner = classes[classes.index(main.MutationAuditFallbackMiddleware) + 1 :]
    assert BaseHTTPMiddleware not in inner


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
