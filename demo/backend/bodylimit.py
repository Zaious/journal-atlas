"""Refuse an oversized request body before all of it has been read.

The character limits on the request models apply only after the whole body has
been received and parsed; a 40 MB body was accepted and echoed back (audit of
2026-12-22, BO-19). The largest valid request is a follow-up: a 12,000-character
paper, a 20,000-character recommendation and a question, at most about 110 KB of
UTF-8, a little more with JSON escapes.
"""

from __future__ import annotations

import json

MAX_BODY_BYTES = 256 * 1024


class BodyLimit:
    """ASGI middleware. Collects the body up to the limit and hands it on, or
    answers 413 and stops reading."""

    def __init__(self, app, max_bytes: int = MAX_BODY_BYTES) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http" or scope["method"] in ("GET", "HEAD", "OPTIONS"):
            await self.app(scope, receive, send)
            return
        declared = dict(scope["headers"]).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > self.max_bytes:
            await self._refuse(send)
            return
        body, more = bytearray(), True
        while more:
            message = await receive()
            if message["type"] != "http.request":  # the client went away
                return
            body += message.get("body", b"")
            if len(body) > self.max_bytes:
                await self._refuse(send)
                return
            more = message.get("more_body", False)

        delivered = False

        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)

    async def _refuse(self, send) -> None:
        content = json.dumps({"message": "The request is too large.", "code": "too_large"}).encode()
        await send({"type": "http.response.start", "status": 413, "headers": [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(content)).encode()),
            (b"connection", b"close"),
        ]})
        await send({"type": "http.response.body", "body": content})
