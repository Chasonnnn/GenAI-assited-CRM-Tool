import asyncio
import logging
import warnings
from uuid import uuid4

import pytest


@pytest.mark.asyncio
async def test_websocket_pubsub_no_redis(monkeypatch):
    import app.core.websocket as websocket

    monkeypatch.setattr(websocket, "get_async_redis_client", lambda: None)
    monkeypatch.setattr(websocket, "get_async_redis_pubsub_client", lambda: None)

    # Should no-op without raising
    await websocket._publish_ws_event({"type": "noop"})
    await websocket.start_websocket_event_listener()
    await websocket.start_session_revocation_listener()


@pytest.mark.asyncio
async def test_websocket_send_records_safe_redis_publish_failure(monkeypatch, caplog):
    import app.core.websocket as websocket

    class FailingRedis:
        async def publish(self, channel, payload):
            del channel, payload
            raise ConnectionError("redis endpoint details must not be logged")

    monkeypatch.setattr(websocket, "get_async_redis_client", lambda: FailingRedis())

    await websocket.send_ws_to_user(uuid4(), {"type": "task.updated", "secret": "hidden"})

    record = next(record for record in caplog.records if record.msg == "ws_event_publish_failed")
    assert record.event == "ws_event_publish_failed"
    assert record.channel == websocket.WEBSOCKET_EVENT_CHANNEL
    assert record.error_class == "ConnectionError"
    assert record.target == "user"
    assert record.message_type == "task.updated"
    assert record.user_id
    assert "redis endpoint details" not in record.getMessage()
    assert "hidden" not in record.getMessage()


def test_session_revocation_publish_without_redis(monkeypatch):
    import app.core.websocket as websocket
    from app.services import session_service

    called = {"count": 0}

    def _notify(token_hash: str) -> None:
        called["count"] += 1

    monkeypatch.setattr(websocket.manager, "notify_revocation", _notify)
    monkeypatch.setattr(session_service, "get_sync_redis_client", lambda: None)

    session_service._publish_session_revoked("token")
    assert called["count"] == 1


@pytest.mark.asyncio
async def test_listener_closes_real_pubsub_without_deprecated_call(monkeypatch, caplog):
    import redis.asyncio as redis

    import app.core.websocket as websocket

    client = redis.Redis(host="127.0.0.1", port=1, socket_connect_timeout=0.2, retry=None)
    monkeypatch.setattr(websocket, "get_async_redis_pubsub_client", lambda: client)
    caplog.set_level(logging.DEBUG, logger=websocket.logger.name)

    async def noop(message):
        del message

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        task = asyncio.create_task(websocket._listen_channel("test-channel", noop))
        for _ in range(200):
            if any(record.levelno >= logging.WARNING for record in caplog.records):
                break
            await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        await client.aclose()

    assert any(record.levelno >= logging.WARNING for record in caplog.records)
    assert [record.msg for record in caplog.records if "close_failed" in str(record.msg)] == []
    assert [str(w.message) for w in caught if issubclass(w.category, DeprecationWarning)] == []
