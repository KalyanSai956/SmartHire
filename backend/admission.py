"""Bound the single Render worker's memory use during concurrent uploads."""

import asyncio

from fastapi.responses import JSONResponse


class LimitWork:
    """Queue briefly before parsing bodies, starting work or reserving quota."""

    def __init__(self, app, max_waiting=4, wait_seconds=45):
        self.app = app
        self.slot = asyncio.Lock()
        self.waiting = 0
        self.max_waiting = max_waiting
        self.wait_seconds = wait_seconds

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["method"] not in {"POST", "PATCH"}
            or not scope["path"].startswith("/api/runs")
        ):
            return await self.app(scope, receive, send)
        headers = dict(scope["headers"])
        if not headers.get(b"authorization"):
            return await JSONResponse(
                {"detail": "Sign in to continue."}, status_code=401
            )(scope, receive, send)
        size = headers.get(b"content-length", b"")
        if not size.isdigit() or len(size) > 10 or int(size) > 6 * 1024 * 1024:
            return await JSONResponse(
                {"detail": "Use a resume up to 5 MB."}, status_code=413
            )(scope, receive, send)

        busy = JSONResponse(
            {"detail": "The resume queue is busy. Retry shortly. No credit was used."},
            status_code=503,
            headers={"Retry-After": "5"},
        )
        if self.waiting >= self.max_waiting:
            return await busy(scope, receive, send)
        self.waiting += 1
        try:
            async with asyncio.timeout(self.wait_seconds):
                await self.slot.acquire()
        except TimeoutError:
            return await busy(scope, receive, send)
        finally:
            self.waiting -= 1
        try:
            # Keep the slot until the final streaming event or disconnection.
            await self.app(scope, receive, send)
        finally:
            self.slot.release()
