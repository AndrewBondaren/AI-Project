"""Retiring the legacy DAG must not consume pending input or hide saved messages."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.deps import get_container
from app.api.routes.chat import router
from app.application.cancellation.sessionSnapshot import SessionSnapshot
from app.application.cancellation.snapshotStore import snapshot_store


class ChatRouteTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        app = FastAPI()
        app.include_router(router, prefix="/api")
        self.container = Mock()

        def resolve_container():
            return self.container

        app.dependency_overrides[get_container] = resolve_container
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)

    async def test_unavailable_execution_preserves_json_sse_and_pending_data(self):
        body = dict(session_id="s", request_id="r", message="hello", meta={},
                    llm_provider="qwen", model="test")
        repo = self.container.session_repository.return_value
        repo.get_by_id = AsyncMock(return_value=SimpleNamespace(world_uid="w", player_character_id="p"))
        saved = SessionSnapshot("s", {}, {}, "intent_detection", "pending")
        snapshot_store.save(saved)
        self.addCleanup(snapshot_store.delete, "s")
        response = await self.client.post("/api/chat", json=body)
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertFalse(result["ok"])
        self.assertTrue(result["error"])
        for resume in (False, True):
            with self.subTest(resume=resume):
                response = await self.client.post("/api/chat/stream", json={**body, "resume": resume})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.headers["content-type"].startswith("text/event-stream"))
                events = [json.loads(line[6:]) for line in response.text.splitlines() if line.startswith("data: ")]
                self.assertEqual(events, [{"type": "error", "message": result["error"]}])
        self.assertIs(snapshot_store.load("s"), saved)
        repo.touch.assert_not_called()
        self.container.pending_repository.assert_not_called()
        self.container.message_repository.assert_not_called()
        self.container.chat_service.assert_not_called()

    async def test_cancel_route_still_accepts_request_ids(self):
        response = await self.client.delete("/api/chat/stream/r")
        self.assertEqual(response.json(), {"ok": True})

    async def test_history_pending_and_settings_remain_readable(self):
        history = AsyncMock(return_value=[{"message": "saved"}])
        pending = AsyncMock(return_value=SimpleNamespace(player_input="unfinished"))
        self.container.message_repository.return_value = SimpleNamespace(get_history=history)
        self.container.pending_repository.return_value = SimpleNamespace(get=pending)
        response = await self.client.get("/api/chat/history?session_id=s&limit=2")
        self.assertEqual(response.json(), [{"message": "saved"}])
        history.assert_awaited_once_with("s", limit=2)
        response = await self.client.get("/api/chat/pending?session_id=s")
        self.assertEqual(response.json(), {"player_input": "unfinished"})
        pending.assert_awaited_once_with("s")
        self.assertEqual((await self.client.get("/api/chat/settings")).status_code, 200)
