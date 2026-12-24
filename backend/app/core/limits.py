"""Request body size limit, enforced while the body arrives.

The resume route checks its own size limit only after FastAPI has received the
whole upload. This middleware stops a larger body early, whatever the reverse
proxy is set to, so an oversized request can't fill memory or disk.
"""

import json

# Room for the multipart headers and the form fields around the file itself.
MULTIPART_OVERHEAD_BYTES = 1024 * 1024


class BodySizeLimitMiddleware:
    """Pure ASGI middleware: answers 413, with `message`, to any request body over `max_bytes`."""

    def __init__(self, app, max_bytes: int, message: str):
        self.app = app
        self.max_bytes = max_bytes
        self.message = message

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        declared = dict(scope.get("headers", [])).get(b"content-length")
        if declared is not None and declared.isdigit() and int(declared) > self.max_bytes:
            await self._reject(send)
            return

        # No (or a smaller) Content-Length: count the bytes as they arrive.
        received = 0
        too_large = False
        rejected = False

        async def limited_receive():
            nonlocal received, too_large
            if too_large:
                return {"type": "http.disconnect"}
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    too_large = True
                    return {"type": "http.disconnect"}
            return message

        async def guarded_send(message):
            nonlocal rejected
            if not too_large:
                await send(message)
            elif not rejected and message["type"] == "http.response.start":
                rejected = True  # the app's own answer to the cut-off body is replaced
                await self._reject(send)

        try:
            await self.app(scope, limited_receive, guarded_send)
        except Exception:
            if not too_large:
                raise
        if too_large and not rejected:
            await self._reject(send)

    async def _reject(self, send):
        body = json.dumps({"detail": self.message}).encode()
        await send({
            "type": "http.response.start",
            "status": 413,
            "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()),
                        (b"connection", b"close")],
        })
        await send({"type": "http.response.body", "body": body})
