"""The notifications websocket through a real uvicorn server and a websockets client."""

import asyncio
import logging
from contextlib import asynccontextmanager

import pytest
import uvicorn
from fastapi import FastAPI
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidStatus

from app.core import websocket as websocket_core
from app.core.websocket import MAX_AGE_CLOSE_CODE, MAX_AGE_CLOSE_REASON, manager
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


@pytest.mark.asyncio
async def test_server_closes_socket_at_max_age_with_recycle_code_and_logs_no_disconnect(
    test_auth, monkeypatch
):
    """The server ends each socket before the platform request timeout cuts it (seen as 1005)."""
    monkeypatch.setattr(
        websocket_router, "_authorize_websocket_session", lambda *args: test_auth.org.id
    )
    monkeypatch.setattr(websocket_router, "connection_close_after_seconds", lambda: 0.3)
    collector = _Collector()
    root = logging.getLogger()
    root.addHandler(collector)
    level = root.level
    root.setLevel(logging.DEBUG)
    try:
        async with _serve(_app()) as url:
            async with connect(
                url,
                origin="http://localhost:3000",
                additional_headers={"Cookie": f"{test_auth.cookie_name}={test_auth.token}"},
            ) as client:
                await client.send("ping")
                assert await asyncio.wait_for(client.recv(), timeout=5) == "pong"
                with pytest.raises(ConnectionClosed):
                    await asyncio.wait_for(client.recv(), timeout=5)
                assert client.close_code == MAX_AGE_CLOSE_CODE
                assert client.close_reason == MAX_AGE_CLOSE_REASON
            for _ in range(500):
                if test_auth.user.id not in manager._connections:
                    break
                await asyncio.sleep(0.01)
    finally:
        root.removeHandler(collector)
        root.setLevel(level)

    assert test_auth.user.id not in manager._connections
    assert [r for r in collector.records if r.getMessage() == "websocket_client_disconnect"] == []
    assert [r.getMessage() for r in collector.records if r.levelno >= logging.WARNING] == []


def test_max_connection_age_contract(monkeypatch):
    # Frozen contract shared with apps/web/lib/realtime-close-codes.ts and the Cloud Run timeout.
    assert MAX_AGE_CLOSE_CODE == 4000
    assert MAX_AGE_CLOSE_REASON == "Connection max age reached"
    assert websocket_core.MAX_CONNECTION_AGE_ENV == "WEBSOCKET_MAX_CONNECTION_AGE_SECONDS"

    monkeypatch.delenv("WEBSOCKET_MAX_CONNECTION_AGE_SECONDS", raising=False)
    assert websocket_core.max_connection_age_seconds() == 270

    monkeypatch.setenv("WEBSOCKET_MAX_CONNECTION_AGE_SECONDS", "3300")
    assert websocket_core.max_connection_age_seconds() == 3300

    monkeypatch.setenv("WEBSOCKET_MAX_CONNECTION_AGE_SECONDS", "5")
    assert websocket_core.max_connection_age_seconds() == 30

    monkeypatch.setenv("WEBSOCKET_MAX_CONNECTION_AGE_SECONDS", "five minutes")
    assert websocket_core.max_connection_age_seconds() == 270


def test_close_age_is_jittered_within_the_last_tenth_of_the_limit(monkeypatch):
    monkeypatch.setenv("WEBSOCKET_MAX_CONNECTION_AGE_SECONDS", "200")
    ages = [websocket_core.connection_close_after_seconds() for _ in range(200)]

    assert all(180 <= age <= 200 for age in ages)
    assert len(set(ages)) > 1


def test_invalid_max_connection_age_warns_once_per_process(monkeypatch, caplog):
    websocket_core._parse_max_connection_age.cache_clear()
    monkeypatch.setenv("WEBSOCKET_MAX_CONNECTION_AGE_SECONDS", "not-a-number-xyz")
    caplog.set_level(logging.WARNING, logger=websocket_core.logger.name)

    ages = [websocket_core.connection_close_after_seconds() for _ in range(5)]

    assert all(243 <= age <= 270 for age in ages)
    warnings = [
        r for r in caplog.records if r.getMessage() == "websocket_max_connection_age_invalid"
    ]
    assert len(warnings) == 1
