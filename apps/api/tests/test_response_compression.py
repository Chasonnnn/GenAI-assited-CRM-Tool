"""API responses are gzip-compressed, except small bodies and event streams."""

from __future__ import annotations

import gzip

import httpx
import pytest
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from app import main
from app.utils.sse import STREAM_HEADERS, format_sse


def _compression_kwargs() -> dict:
    for middleware in main.app.user_middleware:
        if middleware.cls is main.GZipMiddleware:
            return middleware.kwargs
    raise AssertionError("GZipMiddleware is not installed")


def _client(app) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


@pytest.mark.asyncio
async def test_large_json_is_compressed_and_unchanged() -> None:
    async with _client(main.app) as client:
        plain = await client.get("/openapi.json", headers={"Accept-Encoding": "identity"})
        async with client.stream(
            "GET", "/openapi.json", headers={"Accept-Encoding": "gzip"}
        ) as response:
            raw = b"".join([chunk async for chunk in response.aiter_raw()])

    assert "content-encoding" not in plain.headers
    assert response.headers["content-encoding"] == "gzip"
    assert "accept-encoding" in response.headers["vary"].lower()
    assert gzip.decompress(raw) == plain.content
    assert len(raw) < len(plain.content) / 4


@pytest.mark.asyncio
async def test_small_response_is_not_compressed() -> None:
    async with _client(main.app) as client:
        response = await client.get("/health/live", headers={"Accept-Encoding": "gzip"})

    assert response.status_code == 200
    assert "content-encoding" not in response.headers


@pytest.mark.asyncio
async def test_event_stream_passes_through_uncompressed() -> None:
    app = FastAPI()
    app.add_middleware(main.GZipMiddleware, **_compression_kwargs())
    event = format_sse("delta", {"text": "x" * 4096})

    @app.get("/stream")
    async def stream() -> StreamingResponse:
        async def events():
            yield event
            yield event

        return StreamingResponse(events(), headers=STREAM_HEADERS)

    async with _client(app) as client:
        response = await client.get("/stream", headers={"Accept-Encoding": "gzip"})

    assert response.headers["content-encoding"] == "identity"
    assert response.text == event * 2
