"""Response compression that leaves resumable downloads alone."""

from __future__ import annotations

from starlette.datastructures import Headers
from starlette.middleware.gzip import GZipMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class ResponseCompressionMiddleware:
    """Compress with Starlette's GZipMiddleware, except responses with Accept-Ranges.

    A client resumes such a download with the ETag of the first response. Starlette
    keeps the ETag of the plain file on the gzip body and never compresses a 206, so
    the client would join a gzip start to a plain end.
    """

    def __init__(self, app: ASGIApp, minimum_size: int = 500, compresslevel: int = 9) -> None:
        self.app = app
        self.minimum_size = minimum_size
        self.compresslevel = compresslevel

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def app(scope: Scope, receive: Receive, compressed_send: Send) -> None:
            target = compressed_send

            async def choose_send(message: Message) -> None:
                nonlocal target
                if message["type"] == "http.response.start" and "accept-ranges" in Headers(
                    raw=message.get("headers", [])
                ):
                    target = send
                await target(message)

            await self.app(scope, receive, choose_send)

        await GZipMiddleware(app, minimum_size=self.minimum_size, compresslevel=self.compresslevel)(
            scope, receive, send
        )
