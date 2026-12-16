import asyncio
import unittest

from backend.admission import LimitWork


class AdmissionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.started = asyncio.Event()
        self.finish = asyncio.Event()
        self.entered = []

        async def handler(scope, receive, send):
            self.entered.append(scope["path"])
            if scope["method"] == "POST":
                self.started.set()
                await self.finish.wait()
            await send({"type": "http.response.start", "status": 200})
            await send({"type": "http.response.body", "body": b""})

        self.gate = LimitWork(handler, max_waiting=1)

    async def request(self, name, method="POST", size=512, auth=True):
        headers = [(b"content-length", str(size).encode())]
        if auth:
            headers.append((b"authorization", b"Bearer synthetic"))
        scope = {
            "type": "http",
            "method": method,
            "path": "/api/runs/" + name,
            "headers": headers,
        }
        response = []

        async def send(event):
            response.append(event)

        await self.gate(scope, None, send)
        return response[0]["status"]

    async def test_queue_and_overflow(self):
        first = asyncio.create_task(self.request("first"))
        await self.started.wait()
        second = asyncio.create_task(self.request("second"))
        await asyncio.sleep(0)
        self.assertEqual(await self.request("full"), 503)
        self.assertEqual(await self.request("history", method="GET"), 200)
        self.assertEqual(self.entered, ["/api/runs/first", "/api/runs/history"])
        self.finish.set()
        self.assertEqual(await asyncio.gather(first, second), [200, 200])
        self.assertEqual(self.entered[-1], "/api/runs/second")
        self.assertFalse(self.gate.slot.locked())

    async def test_timeout_and_cancel_release_slot(self):
        first = asyncio.create_task(self.request("first"))
        await self.started.wait()
        self.gate.wait_seconds = 0.01
        self.assertEqual(await self.request("timeout"), 503)
        self.assertEqual(self.gate.waiting, 0)
        first.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await first
        self.finish.set()
        self.assertEqual(await self.request("retry"), 200)
        self.assertNotIn("/api/runs/timeout", self.entered)

    async def test_reject_before_body_or_quota(self):
        self.assertEqual(await self.request("huge", size=7 * 1024 * 1024), 413)
        self.assertEqual(await self.request("guest", auth=False), 401)
        self.assertFalse(self.entered)
