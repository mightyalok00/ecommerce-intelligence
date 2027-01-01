"""Request correlation and time to response headers. No body buffering."""
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders


class TraceRequests:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = time.perf_counter()
        ids = Headers(scope=scope).getlist("x-request-id")
        valid = len(ids) == 1 and re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", ids[0])
        token = ids[0] if valid else uuid.uuid4().hex
        scope.setdefault("state", {})["request_id"] = token

        async def traced(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = token
                elapsed = (time.perf_counter() - started) * 1000
                headers.append("Server-Timing", f"app;dur={elapsed:.3f}")
            await send(message)

        await self.app(scope, receive, traced)
