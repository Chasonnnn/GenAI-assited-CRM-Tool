"""The notifications websocket through a real uvicorn server and a websockets client."""

import asyncio
import logging
from contextlib import asynccontextmanager

import pytest
import uvicorn
from fastapi import FastAPI
from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus

from app.core.websocket import manager
from app.routers import websocket as websocket_router


@asynccontextmanager
async def _serve(app):
    config = uvicorn.Config(
        app, host="127.0.0.1", port=0, lifespan="off", log_level="warning", ws="auto"
    )
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    try:
        while not server.started:
            if task.done():
                await task
                raise RuntimeError("uvicorn exited before startup")
            await asyncio.sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        yield f"ws://127.0.0.1:{port}/ws/notifications"
    finally:
        server.should_exit = True
        await asyncio.wait_for(task, timeout=10)


def _app():
    app = FastAPI()
    app.include_router(websocket_router.router)
    return app


@pytest.mark.asyncio
async def test_notifications_websocket_rejects_handshake_without_session_cookie():
    async with _serve(_app()) as url:
        with pytest.raises(InvalidStatus) as rejected:
            async with connect(url, origin="http://localhost:3000"):
                pass
    assert rejected.value.response.status_code == 403


@pytest.mark.asyncio
async def test_notifications_websocket_accepts_session_and_answers_ping(test_auth, monkeypatch):
    seen = []

    def authorize(token_hash, user_id, org_id, origin):
        seen.append((user_id, org_id, origin))
        return org_id

    monkeypatch.setattr(websocket_router, "_authorize_websocket_session", authorize)
    async with _serve(_app()) as url:
        async with connect(
            url,
            origin="http://localhost:3000",
            additional_headers={"Cookie": f"{test_auth.cookie_name}={test_auth.token}"},
        ) as client:
            await client.send("ping")
            assert await asyncio.wait_for(client.recv(), timeout=5) == "pong"
        for _ in range(100):
            if test_auth.user.id not in manager._connections:
                break
            await asyncio.sleep(0.01)

    assert seen == [(test_auth.user.id, test_auth.org.id, "http://localhost:3000")]
    assert test_auth.user.id not in manager._connections


class _Collector(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)


@pytest.mark.asyncio
@pytest.mark.parametrize("close", ["abort", "clean"])
async def test_client_drop_logs_one_info_event_and_no_error(test_auth, monkeypatch, close):
    """uvicorn ws=auto (websockets-sansio) logs nothing for a dropped client; the router does."""
    monkeypatch.setattr(
        websocket_router, "_authorize_websocket_session", lambda *args: test_auth.org.id
    )
    collector = _Collector()
    root = logging.getLogger()
    root.addHandler(collector)
    level = root.level
    root.setLevel(logging.DEBUG)
    try:
        async with _serve(_app()) as url:
            client = await connect(
                url,
                origin="http://localhost:3000",
                additional_headers={"Cookie": f"{test_auth.cookie_name}={test_auth.token}"},
            )
            await client.send("ping")
            assert await asyncio.wait_for(client.recv(), timeout=5) == "pong"
            if close == "abort":
                client.transport.abort()
            else:
                await client.close()
            for _ in range(500):
                if test_auth.user.id not in manager._connections:
                    break
                await asyncio.sleep(0.01)
            await manager.send_to_user(test_auth.user.id, {"type": "after-close"})
    finally:
        root.removeHandler(collector)
        root.setLevel(level)

    assert test_auth.user.id not in manager._connections
    events = [
        record
        for record in collector.records
        if record.getMessage() == "websocket_client_disconnect"
    ]
    if close == "abort":
        # uvicorn reports 1005 (no status received) for a drop after the handshake.
        assert [(record.levelno, record.websocket_close_code) for record in events] == [
            (logging.INFO, 1005)
        ]
    else:
        assert events == []
    assert [r.getMessage() for r in collector.records if r.levelno >= logging.WARNING] == []
    assert [r for r in collector.records if r.exc_info] == []
