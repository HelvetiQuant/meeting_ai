"""WebSocket connection manager — per-meeting channels."""
from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

import structlog
from fastapi import WebSocket

log = structlog.get_logger(__name__)


class WebSocketManager:
    def __init__(self) -> None:
        # meeting_id → set of active WebSocket connections
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect(self, meeting_id: str, ws: WebSocket) -> None:
        await ws.accept()
        self._connections[meeting_id].add(ws)
        log.info("ws.connected", meeting_id=meeting_id, total=len(self._connections[meeting_id]))

    def disconnect(self, meeting_id: str, ws: WebSocket) -> None:
        self._connections[meeting_id].discard(ws)
        log.info("ws.disconnected", meeting_id=meeting_id)

    async def broadcast_to_meeting(self, meeting_id: str, payload: dict[str, Any]) -> None:
        dead: list[WebSocket] = []
        for ws in list(self._connections.get(meeting_id, set())):
            try:
                await ws.send_text(json.dumps(payload))
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(meeting_id, ws)

    async def send_personal(self, ws: WebSocket, payload: dict[str, Any]) -> None:
        try:
            await ws.send_text(json.dumps(payload))
        except Exception as exc:
            log.warning("ws.send_personal_failed", error=str(exc))

    def active_count(self, meeting_id: str) -> int:
        return len(self._connections.get(meeting_id, set()))


ws_manager = WebSocketManager()
