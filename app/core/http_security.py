import asyncio
from collections import deque
from time import monotonic

from starlette.responses import JSONResponse


MAX_BODY_BYTES = 128 * 1024

# Global endpoint budgets: (requests, seconds).
RULES = {
    "/api/auth/login": (20, 60),
    "/api/auth/register": (10, 60),
    "/api/guest/session": (30, 3600),
    "/api/guest/chat": (60, 3600),
    "/api/chat": (120, 3600),
}

AUTH_PATHS = {
    "/api/auth/login",
    "/api/auth/register",
}


class HTTPSecurityMiddleware:

    def __init__(self, app):
        self.app = app
        self.events = {
            path: deque() for path in RULES
        }
        self.auth_active = 0

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"].rstrip("/") or "/"
        method = scope["method"]

        async def secured_send(message):

            if message["type"] == "http.response.start":

                headers = list(message.get("headers", []))

                security_headers = {
                    b"x-content-type-options": b"nosniff",
                    b"referrer-policy": b"no-referrer",
                }

                if path.startswith("/api/"):
                    security_headers[b"cache-control"] = (
                        b"no-store"
                    )

                headers = [
                    (key, value)
                    for key, value in headers
                    if key.lower() not in security_headers
                ]

                headers.extend(security_headers.items())
                message = {**message, "headers": headers}

            await send(message)

        async def reject(status, detail, headers=None):

            response = JSONResponse(
                {"detail": detail},
                status_code=status,
                headers=headers,
            )

            await response(scope, receive, secured_send)

        if method == "POST" and path in RULES:

            limit, window = RULES[path]
            queue = self.events[path]
            now = monotonic()

            while queue and now - queue[0] >= window:
                queue.popleft()

            if len(queue) >= limit:
                retry = max(
                    1,
                    int(window - (now - queue[0])) + 1,
                )

                await reject(
                    429,
                    "Service rate limit reached.",
                    {"Retry-After": str(retry)},
                )
                return

            queue.append(now)

        auth_request = (
            method == "POST" and path in AUTH_PATHS
        )

        if auth_request:

            if self.auth_active >= 2:

                await reject(
                    429,
                    "Authentication service is busy.",
                    {"Retry-After": "5"},
                )
                return

            self.auth_active += 1

        try:

            headers = dict(scope.get("headers", []))
            content_length = headers.get(b"content-length")

            if content_length is not None:
                try:
                    length = int(content_length)

                    if length < 0:
                        raise ValueError

                except ValueError:
                    await reject(400, "Invalid request length.")
                    return

                if length > MAX_BODY_BYTES:
                    await reject(413, "Request too large.")
                    return

            if method in {"POST", "PUT", "PATCH", "DELETE"}:

                body = bytearray()

                try:
                    async with asyncio.timeout(10):

                        while True:

                            message = await receive()

                            if message["type"] == "http.disconnect":
                                return

                            chunk = message.get("body", b"")

                            if len(body) + len(chunk) > MAX_BODY_BYTES:
                                await reject(
                                    413, "Request too large."
                                )
                                return

                            body.extend(chunk)

                            if not message.get("more_body", False):
                                break

                except TimeoutError:
                    await reject(408, "Request body timed out.")
                    return

                delivered = False

                async def replay_receive():
                    nonlocal delivered

                    if not delivered:
                        delivered = True

                        return {
                            "type": "http.request",
                            "body": bytes(body),
                            "more_body": False,
                        }

                    return await receive()

                await self.app(
                    scope, replay_receive, secured_send
                )

            else:

                await self.app(
                    scope, receive, secured_send
                )

        finally:
            if auth_request:
                self.auth_active -= 1
