"""API responses are gzip-compressed, except small bodies, event streams, and file downloads."""

from __future__ import annotations

import gzip

import httpx
import pytest
from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse

from app import main
from app.utils.sse import STREAM_HEADERS, format_sse


def _compression_kwargs() -> dict:
    for middleware in main.app.user_middleware:
        if middleware.cls is main.ResponseCompressionMiddleware:
            return middleware.kwargs
    raise AssertionError("ResponseCompressionMiddleware is not installed")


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
    app.add_middleware(main.ResponseCompressionMiddleware, **_compression_kwargs())
    event = format_sse("delta", {"text": "x" * 4096})

    @app.get("/stream")
    async def stream() -> StreamingResponse:
        async def events():
            yield event
            yield event

        return StreamingResponse(events(), media_type="text/event-stream", headers=STREAM_HEADERS)

    async with _client(app) as client:
        response = await client.get("/stream", headers={"Accept-Encoding": "gzip"})

    assert response.headers["content-encoding"] == "identity"
    assert response.text == event * 2


@pytest.mark.asyncio
async def test_resumed_file_download_matches_the_file(tmp_path) -> None:
    content = b"".join(b"row %d, value\n" % row for row in range(5000))
    path = tmp_path / "export.csv"
    path.write_bytes(content)
    app = FastAPI()
    app.add_middleware(main.ResponseCompressionMiddleware, **_compression_kwargs())

    @app.get("/export")
    def export() -> FileResponse:
        return FileResponse(path, media_type="text/csv", filename=path.name)

    async with _client(app) as client:
        first = await client.get("/export", headers={"Accept-Encoding": "gzip"})
        half = len(content) // 2
        rest = await client.get(
            "/export",
            headers={
                "Accept-Encoding": "gzip",
                "Range": f"bytes={half}-",
                "If-Range": first.headers["etag"],
            },
        )

    assert "content-encoding" not in first.headers
    assert int(first.headers["content-length"]) == len(content)
    assert rest.status_code == 206
    assert first.content[:half] + rest.content == content
