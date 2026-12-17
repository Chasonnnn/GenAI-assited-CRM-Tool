"""Exercise the installed OpenAI and Google SDKs through local HTTP transports."""

import asyncio
import base64
import json
import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx2
import pytest
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from google import genai
from google.genai import types
from openai import AsyncOpenAI

from app.db.models import AIStudioSettings
from app.services import ai_provider, ai_studio_service, transcription_service


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["gemini", "vertex_express", "vertex_scoped", "vertex_wif"])
async def test_sdk_chat_stream_and_audio_parts_preserve_provider_contract(monkeypatch, mode):
    requests = []
    response = {
        "candidates": [{"content": {"role": "model", "parts": [{"text": "Hello"}]}}],
        "usageMetadata": {
            "promptTokenCount": 7,
            "candidatesTokenCount": 3,
            "totalTokenCount": 10,
        },
    }

    def handler(request):
        requests.append(request)
        if "streamGenerateContent" in request.url.path:
            return httpx2.Response(
                200,
                headers={"content-type": "text/event-stream"},
                content=f"data: {json.dumps(response)}\n\n".encode(),
            )
        return httpx2.Response(200, json=response)

    real_client = genai.Client
    async with httpx2.AsyncClient(transport=httpx2.MockTransport(handler)) as http_client:

        def make_client(**kwargs):
            options = kwargs.pop("http_options", types.HttpOptions())
            options.httpx_async_client = http_client
            return real_client(**kwargs, http_options=options)

        monkeypatch.setattr(ai_provider.genai, "Client", make_client)
        if mode == "gemini":
            provider = ai_provider.GeminiProvider("synthetic-key")
        elif mode == "vertex_wif":
            provider = ai_provider.VertexWIFProvider(
                ai_provider.VertexWIFConfig(
                    "synthetic-project", "us", "audience", "account", uuid4()
                )
            )
            provider._credentials.token = "synthetic-access-token"
            provider._credentials.expiry = (datetime.now(UTC) + timedelta(hours=1)).replace(
                tzinfo=None
            )
        else:
            provider = ai_provider.VertexAPIKeyProvider(
                ai_provider.VertexAPIKeyConfig(
                    "synthetic-key",
                    "synthetic-project" if mode == "vertex_scoped" else None,
                    "us" if mode == "vertex_scoped" else None,
                )
            )
        try:
            messages = [
                ai_provider.ChatMessage("system", "Be concise"),
                ai_provider.ChatMessage("user", "Hi"),
            ]
            chat = await provider.chat(messages)
            assert (chat.content, chat.prompt_tokens, chat.completion_tokens) == ("Hello", 7, 3)
            chunks = [chunk async for chunk in provider.stream_chat(messages)]
            assert chunks[0].text == "Hello"
            assert chunks[-1].is_final and chunks[-1].total_tokens == 10
            text = await provider.generate_text_with_parts(
                parts=[types.Part.from_bytes(data=b"synthetic-audio", mime_type="audio/wav")]
            )
            assert text == "Hello"
            assert len(requests) == 3
            assert all("gemini-3.8-flash" in request.url.path for request in requests)
            body = json.loads(requests[0].content)
            assert body["systemInstruction"]["parts"][0]["text"] == "Be concise"
            part = types.Part.model_validate(
                json.loads(requests[2].content)["contents"][0]["parts"][0]
            )
            assert part.inline_data.mime_type == "audio/wav"
            assert part.inline_data.data == b"synthetic-audio"
            if mode == "vertex_wif":
                assert requests[0].headers["authorization"] == "Bearer synthetic-access-token"
            else:
                assert requests[0].headers["x-goog-api-key"] == "synthetic-key"
            assert ("aiplatform" in requests[0].url.host) == (mode != "gemini")
            version = "v1beta" if mode == "gemini" else "v1"
            assert all(request.url.path.startswith(f"/{version}/") for request in requests)
            assert all(request.headers["x-server-timeout"] == "240" for request in requests)
            assert provider._client._api_client._http_options.timeout == 240_000
        finally:
            await provider._client.aio.aclose()
            provider._client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "outcome",
    ["generate", "edit", "responses_error", "images_error", "responses_cancel", "images_cancel"],
)
async def test_studio_sdk_releases_transport_after_generation(monkeypatch, outcome):
    """The real SDK releases connections on completion, failure, and task cancellation."""
    blocked = asyncio.Event()
    draft = {
        "audience": "Synthetic audience",
        "caption": "Synthetic caption",
        "hashtags": ["synthetic"],
        "image_prompt": "Synthetic image prompt",
    }

    async def handler(request):
        phase = "responses" if request.url.path.endswith("/responses") else "images"
        if outcome == f"{phase}_cancel":
            blocked.set()
            await asyncio.Event().wait()
        if outcome == f"{phase}_error":
            return httpx2.Response(400, json={"error": {"message": "synthetic-private-provider"}})
        if phase == "responses":
            return httpx2.Response(
                200,
                json={
                    "id": "resp_synthetic",
                    "object": "response",
                    "created_at": 0,
                    "status": "completed",
                    "model": "gpt-5.5",
                    "output": [
                        {
                            "id": "msg_synthetic",
                            "type": "message",
                            "role": "assistant",
                            "status": "completed",
                            "content": [
                                {
                                    "type": "output_text",
                                    "text": json.dumps(draft),
                                    "annotations": [],
                                }
                            ],
                        }
                    ],
                },
            )
        return httpx2.Response(
            200,
            json={
                "created": 0,
                "data": [{"b64_json": base64.b64encode(b"synthetic-image").decode()}],
            },
        )

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
    sdk_clients = []

    def make_client(**kwargs):
        client = AsyncOpenAI(**kwargs, http_client=http_client)
        sdk_clients.append(client)
        return client

    monkeypatch.setattr(ai_studio_service, "AsyncOpenAI", make_client)
    request = ai_studio_service.AIStudioGenerateRequest(
        brief="Synthetic post brief",
        platform="linkedin",
        format="feed",
        tone="professional",
        reference_images=(
            [
                ai_studio_service.AIStudioReferenceImage(
                    filename="synthetic.png",
                    mime_type="image/png",
                    data_base64=base64.b64encode(b"synthetic-reference").decode(),
                )
            ]
            if outcome == "edit"
            else []
        ),
    )
    generation = ai_studio_service._generate_with_openai(
        api_key="synthetic-key",
        studio_settings=AIStudioSettings(
            agents_md="Synthetic instructions", skills_md="Synthetic skills"
        ),
        request=request,
    )
    try:
        if outcome.endswith("_cancel"):
            task = asyncio.create_task(generation)
            try:
                await asyncio.wait_for(blocked.wait(), timeout=5)
            finally:
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
        elif outcome.endswith("_error"):
            with pytest.raises(ai_studio_service.AIStudioGenerationError) as exc:
                await generation
            assert str(exc.value) == "OpenAI generation failed"
        else:
            asset = await generation
            assert (asset.audience, asset.caption, asset.hashtags, asset.image_bytes) == (
                "Synthetic audience",
                "Synthetic caption",
                ["#synthetic"],
                b"synthetic-image",
            )
        assert http_client.is_closed
        assert sdk_clients[0].is_closed()
    finally:
        await http_client.aclose()


_STUDIO_DRAFT = {
    "audience": "Synthetic audience",
    "caption": "private-caption-canary",
    "hashtags": ["synthetic"],
    "image_prompt": "Synthetic image prompt",
}


def _studio_request(brief: str = "Synthetic post brief"):
    return ai_studio_service.AIStudioGenerateRequest(
        brief=brief,
        platform="linkedin",
        format="feed",
        tone="professional",
        reference_images=[],
    )


def _responses_payload(draft: dict) -> dict:
    return {
        "id": "resp_synthetic",
        "object": "response",
        "created_at": 0,
        "status": "completed",
        "model": "gpt-5.5",
        "output": [
            {
                "id": "msg_synthetic",
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": json.dumps(draft), "annotations": []}],
            }
        ],
    }


@asynccontextmanager
async def _local_server(app):
    config = uvicorn.Config(app, host="127.0.0.1", port=0, lifespan="off", log_level="warning")
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    try:
        while not server.started:
            if task.done():
                await task
                raise RuntimeError("uvicorn exited before startup")
            await asyncio.sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        await asyncio.wait_for(task, timeout=10)


def _transport_log_text(caplog) -> str:
    records = [
        record for record in caplog.records if record.name.split(".")[0] in {"httpx2", "httpcore2"}
    ]
    assert {record.name.split(".")[0] for record in records} == {"httpx2", "httpcore2"}
    return "\n".join(record.getMessage() for record in records)


@pytest.mark.asyncio
async def test_studio_sdk_timeout_keeps_defaults_and_fails_sanitized(monkeypatch):
    """A transport timeout uses the SDK's default retries, then fails with a generic error."""
    attempts = []
    sdk_clients = []

    async def handler(request):
        attempts.append(request.url.path)
        raise httpx2.ReadTimeout("private-timeout-detail", request=request)

    http_client = httpx2.AsyncClient(transport=httpx2.MockTransport(handler))
    real_client = ai_studio_service.AsyncOpenAI

    def make_client(**kwargs):
        client = real_client(**kwargs, http_client=http_client)
        sdk_clients.append(client)
        return client

    monkeypatch.setattr(ai_studio_service, "AsyncOpenAI", make_client)
    try:
        with pytest.raises(ai_studio_service.AIStudioGenerationError) as exc:
            await ai_studio_service._generate_with_openai(
                api_key="synthetic-key",
                studio_settings=AIStudioSettings(agents_md="Synthetic", skills_md="Synthetic"),
                request=_studio_request(),
            )
        assert str(exc.value) == "OpenAI generation failed"
        assert "private-timeout-detail" not in str(exc.value)
        assert sdk_clients[0].timeout == 90.0
        assert sdk_clients[0].max_retries == 2
        assert attempts == ["/v1/responses"] * 3
        assert sdk_clients[0].is_closed()
    finally:
        await http_client.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["success", "provider_error"])
async def test_studio_sdk_default_transport_logs_no_key_prompt_or_body(
    monkeypatch, caplog, outcome
):
    """The SDK's own httpx2 transport, over a real socket, logs no key, prompt or body."""
    seen = []
    upstream = FastAPI()

    @upstream.post("/v1/responses")
    async def responses(request: Request):
        seen.append((request.headers.get("authorization"), await request.body()))
        if outcome == "provider_error":
            return JSONResponse(
                {"error": {"message": "private-provider-error-body"}}, status_code=400
            )
        return _responses_payload(_STUDIO_DRAFT)

    @upstream.post("/v1/images/generations")
    async def images():
        return {"created": 0, "data": [{"b64_json": base64.b64encode(b"img").decode()}]}

    caplog.set_level(logging.INFO)
    caplog.set_level(logging.DEBUG, logger="httpx2")
    caplog.set_level(logging.DEBUG, logger="httpcore2")
    async with _local_server(upstream) as base:
        monkeypatch.setenv("OPENAI_BASE_URL", f"{base}/v1")
        generation = ai_studio_service._generate_with_openai(
            api_key="sk-private-key-canary",
            studio_settings=AIStudioSettings(agents_md="Synthetic", skills_md="Synthetic"),
            request=_studio_request("private-brief-canary"),
        )
        if outcome == "provider_error":
            with pytest.raises(ai_studio_service.AIStudioGenerationError) as exc:
                await generation
            assert str(exc.value) == "OpenAI generation failed"
        else:
            asset = await generation
            assert asset.caption == "private-caption-canary"

    assert seen[0][0] == "Bearer sk-private-key-canary"
    assert b"private-brief-canary" in seen[0][1]
    transport_text = _transport_log_text(caplog)
    for private in (
        "sk-private-key-canary",
        "private-brief-canary",
        "private-caption-canary",
        "private-provider-error-body",
    ):
        assert private not in transport_text
        assert private not in caplog.text


def _genai_payload(text: str) -> dict:
    return {
        "candidates": [{"content": {"role": "model", "parts": [{"text": text}]}}],
        "usageMetadata": {"promptTokenCount": 7, "candidatesTokenCount": 3, "totalTokenCount": 10},
    }


# google-genai 2.x and 3.x subclass aiohttp.ClientSession on their default async transport.
_AIOHTTP_SUBCLASS_WARNING = pytest.mark.filterwarnings(
    "ignore:Inheritance class AiohttpClientSession from ClientSession is discouraged"
    ":DeprecationWarning"
)


def _genai_upstream(seen: list, release: asyncio.Event, *, slow: bool = False) -> FastAPI:
    upstream = FastAPI()

    @upstream.post("/{path:path}")
    async def generate(path: str, request: Request):
        body = await request.body()
        seen.append((path, request.headers, body))
        if slow:
            await asyncio.wait_for(release.wait(), timeout=10)
        if b"private-error-canary" in body:
            return JSONResponse(
                {
                    "error": {
                        "code": 400,
                        "message": "private-provider-error-body",
                        "status": "INVALID_ARGUMENT",
                    }
                },
                status_code=400,
            )
        payload = _genai_payload("private-answer-canary")
        if path.endswith(":streamGenerateContent"):
            return Response(
                f"data: {json.dumps(payload)}\n\n".encode(), media_type="text/event-stream"
            )
        return payload

    return upstream


def _genai_provider(mode: str):
    if mode == "gemini":
        return ai_provider.GeminiProvider("private-gemini-key-canary")
    return ai_provider.VertexAPIKeyProvider(
        ai_provider.VertexAPIKeyConfig("private-gemini-key-canary")
    )


def _private_free(caplog, *private: str) -> None:
    sdk_text = "\n".join(
        record.getMessage()
        for record in caplog.records
        if record.name.split(".")[0] in {"httpx2", "httpcore2", "aiohttp", "google_genai"}
    )
    for value in private:
        assert value not in sdk_text
        assert value not in caplog.text


@_AIOHTTP_SUBCLASS_WARNING
@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["gemini", "vertex_express"])
async def test_genai_default_transport_over_socket_keeps_contract_and_logs(
    monkeypatch, caplog, mode
):
    """The client the app builds, with its default transport, against a local server."""
    seen = []
    release = asyncio.Event()
    caplog.set_level(logging.DEBUG)
    async with _local_server(_genai_upstream(seen, release)) as base:
        monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", base)
        monkeypatch.setenv("GOOGLE_VERTEX_BASE_URL", base)
        provider = _genai_provider(mode)
        try:
            messages = [ai_provider.ChatMessage("user", "private-prompt-canary")]
            chat = await provider.chat(messages)
            assert chat.content == "private-answer-canary"
            chunks = [chunk async for chunk in provider.stream_chat(messages)]
            assert chunks[0].text == "private-answer-canary"
            assert chunks[-1].is_final and chunks[-1].total_tokens == 10
            transcript = await transcription_service._transcribe_with_provider(
                provider, b"private-audio-canary", "audio/wav", "en", None, "gemini-3.8-flash"
            )
            assert transcript == "private-answer-canary"
            with pytest.raises(genai.errors.ClientError) as failure:
                await provider.chat([ai_provider.ChatMessage("user", "private-error-canary")])
            assert failure.value.code == 400
        finally:
            await provider._client.aio.aclose()
            provider._client.close()

    version = "v1beta" if mode == "gemini" else "v1"
    assert len(seen) == 4
    for path, headers, _ in seen:
        assert path.startswith(f"{version}/")
        assert "gemini-3.8-flash" in path
        assert headers["x-server-timeout"] == "240"
        assert headers["x-goog-api-key"] == "private-gemini-key-canary"
    assert b"private-prompt-canary" in seen[0][2]
    _private_free(
        caplog,
        "private-gemini-key-canary",
        "private-prompt-canary",
        "private-answer-canary",
        "private-error-canary",
        "private-provider-error-body",
    )


@_AIOHTTP_SUBCLASS_WARNING
@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["timeout", "cancel"])
async def test_genai_default_transport_times_out_and_cancels(monkeypatch, caplog, outcome):
    """The configured timeout bounds a hung request; cancellation releases the client."""
    seen = []
    release = asyncio.Event()
    caplog.set_level(logging.DEBUG)
    monkeypatch.setattr(ai_provider, "_genai_timeout_ms", 200)
    async with _local_server(_genai_upstream(seen, release, slow=True)) as base:
        monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", base)
        provider = _genai_provider("gemini")
        messages = [ai_provider.ChatMessage("user", "private-slow-canary")]
        try:
            if outcome == "timeout":
                with pytest.raises(TimeoutError):
                    await asyncio.wait_for(provider.chat(messages), timeout=5)
                with pytest.raises(transcription_service.TranscriptionError) as failure:
                    await asyncio.wait_for(
                        transcription_service._transcribe_with_provider(
                            provider,
                            b"private-audio-canary",
                            "audio/wav",
                            "en",
                            "private-slow-canary",
                            "gemini-3.8-flash",
                        ),
                        timeout=5,
                    )
                assert str(failure.value) == "Transcription timed out. The file may be too long."
            else:
                task = asyncio.create_task(provider.chat(messages))
                while not seen:
                    await asyncio.sleep(0.01)
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
        finally:
            release.set()
            await provider._client.aio.aclose()
            provider._client.close()

    assert len(seen) == (2 if outcome == "timeout" else 1)
    assert all(headers["x-server-timeout"] == "1" for _, headers, _ in seen)
    _private_free(caplog, "private-gemini-key-canary", "private-slow-canary")


@pytest.mark.asyncio
async def test_worker_loop_builds_genai_clients_with_the_worker_timeout(monkeypatch):
    """Jobs (AI chat, interview transcription) keep 300 s; the API request path uses 240 s."""
    from app import worker

    seen = []

    async def fake_loop(stop_event=None):
        seen.append(ai_provider._genai_http_options(ai_provider.GEMINI_API_VERSION).timeout)

    monkeypatch.setattr(worker, "_worker_loop", fake_loop)
    assert ai_provider._genai_http_options(ai_provider.GEMINI_API_VERSION).timeout == 240_000
    await worker.worker_loop(asyncio.Event())
    assert seen == [300_000]
    assert ai_provider._genai_http_options(ai_provider.GEMINI_API_VERSION).timeout == 240_000
