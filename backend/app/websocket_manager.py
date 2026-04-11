from __future__ import annotations

from collections import defaultdict
from typing import DefaultDict

from fastapi import WebSocket


class WebSocketManager:
    def __init__(self) -> None:
        self._room_connections: DefaultDict[str, list[WebSocket]] = defaultdict(list)

    def register(self, room_code: str, websocket: WebSocket) -> None:
        self._room_connections[room_code].append(websocket)

    def disconnect(self, room_code: str, websocket: WebSocket) -> None:
        connections = self._room_connections.get(room_code)
        if not connections:
            return
        if websocket in connections:
            connections.remove(websocket)
        if not connections:
            self._room_connections.pop(room_code, None)

    async def broadcast(self, room_code: str, message: dict) -> None:
        connections = list(self._room_connections.get(room_code, []))
        stale_connections: list[WebSocket] = []
        for connection in connections:
            try:
                await connection.send_json(message)
            except Exception:
                stale_connections.append(connection)

        if stale_connections:
            for connection in stale_connections:
                self.disconnect(room_code, connection)

