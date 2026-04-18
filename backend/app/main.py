import asyncio
import os
import time
from collections import defaultdict
from typing import DefaultDict

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .api import router, set_room_manager
from .i18n import DEFAULT_LANG, get_messages
from .models import CreateRoomResponse
from .room_manager import RoomManager

_connection_times: dict[str, float] = {}
RATE_LIMIT_WINDOW = 10.0
RATE_LIMIT_CONNECTIONS = 30


def _check_rate_limit(ip: str) -> bool:
    now = time.monotonic()
    for k in list(_connection_times):
        if now - _connection_times[k] >= RATE_LIMIT_WINDOW:
            del _connection_times[k]
    recent = sum(1 for t in _connection_times.values() if now - t < RATE_LIMIT_WINDOW)
    return recent <= RATE_LIMIT_CONNECTIONS


app = FastAPI(title="Bunker API", version="0.1.0")
room_manager = RoomManager()
connection_player_ids: dict[WebSocket, str] = {}

app.include_router(router)
set_room_manager(room_manager)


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

    async def send_to(self, websocket: WebSocket, message: dict) -> bool:
        try:
            await websocket.send_json(message)
            return True
        except RuntimeError:
            # connection already closed from other end
            return False
        except Exception:
            return False


websocket_manager = WebSocketManager()
_cors_origins = os.environ.get("CORS_ORIGINS", "http://localhost").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

WS_PING_TIMEOUT = 3600.0


@app.websocket("/ws")
async def game_socket(websocket: WebSocket) -> None:
    room_code: str | None = None
    joined_player_id: str | None = None
    lang = DEFAULT_LANG
    try:
        await websocket.accept()

        client_ip = "unknown"
        if websocket.client is not None:
            client_ip = getattr(websocket.client, "host", None) or getattr(
                websocket.client, "ip", None
            ) or "unknown"
        if not _check_rate_limit(client_ip):
            await websocket.send_json(
                {"event": "error", "message": "Too many connections"}
            )
            await websocket.close()
            return

        join_message = await asyncio.wait_for(
            websocket.receive_json(), timeout=WS_PING_TIMEOUT
        )
        if join_message.get("action") != "join_room":
            await websocket.send_json(
                {"event": "error", "message": "Send join_room first"}
            )
            await websocket.close()
            return

        join_room_code = str(join_message.get("room_code", "")).upper()
        name = str(join_message.get("name", ""))[:32]
        resume_raw = join_message.get("player_id")
        resume_id = str(resume_raw).strip() if resume_raw else ""
        raw_lang = join_message.get("lang", DEFAULT_LANG)
        lang = raw_lang if raw_lang in ("en", "ru") else DEFAULT_LANG

        room = room_manager.get_room(join_room_code)
        if room is None:
            msg = get_messages(lang)
            await websocket.send_json({"event": "error", "message": msg.room_not_found})
            await websocket.close()
            return

        try:
            room, player = room_manager.join_or_resume(
                join_room_code, name, resume_id or None, lang
            )
        except ValueError as error:
            await websocket.send_json({"event": "error", "message": str(error)})
            await websocket.close()
            return

        room_code = join_room_code
        joined_player_id = player.id
        websocket_manager.register(room_code, websocket)
        connection_player_ids[websocket] = player.id

        await websocket.send_json(
            {"event": "joined", "payload": {"player_id": player.id, "room_code": room_code}}
        )
        await broadcast_personalized_room_state(room_code)

        while True:
            try:
                message = await asyncio.wait_for(
                    websocket.receive_json(), timeout=WS_PING_TIMEOUT
                )
            except asyncio.TimeoutError:
                break

            action = message.get("action")
            player_id = joined_player_id

            if action == "start_game":
                try:
                    room_manager.start_game(room_code, player_id, lang)
                    await broadcast_personalized_room_state(room_code)
                except ValueError as error:
                    await websocket.send_json({"event": "error", "message": str(error)})
                continue

            if action == "reveal_stat":
                stat_name = str(message.get("stat_name", ""))
                try:
                    room_manager.reveal_stat(room_code, player_id, stat_name, lang)
                    await broadcast_personalized_room_state(room_code)
                except ValueError as error:
                    await websocket.send_json({"event": "error", "message": str(error)})
                continue

            if action == "leave_room":
                room_manager.mark_left(room_code, player_id)
                await broadcast_personalized_room_state(room_code)
                websocket_manager.disconnect(room_code, websocket)
                connection_player_ids.pop(websocket, None)
                await websocket.close()
                return

            if action == "kick_player":
                target_raw = message.get("target_id")
                target_id = str(target_raw).strip() if target_raw else ""
                try:
                    room_manager.kick_player(room_code, player_id, target_id, lang)
                    await close_connections_for_player(room_code, target_id)
                    await broadcast_personalized_room_state(room_code)
                except ValueError as error:
                    await websocket.send_json({"event": "error", "message": str(error)})
                continue

            if action == "start_vote":
                try:
                    room_manager.start_vote(room_code, player_id, lang)
                    await broadcast_personalized_room_state(room_code)
                except ValueError as error:
                    await websocket.send_json({"event": "error", "message": str(error)})
                continue

            if action == "cast_vote":
                choice = str(message.get("vote", "")).lower()
                try:
                    room_manager.cast_vote(room_code, player_id, choice, lang)
                    await broadcast_personalized_room_state(room_code)
                except ValueError as error:
                    await websocket.send_json({"event": "error", "message": str(error)})
                continue

            await websocket.send_json({"event": "error", "message": "Unknown action"})

    except WebSocketDisconnect:
        pass
    finally:
        if room_code is not None and joined_player_id is not None:
            room_manager.mark_disconnected(room_code, joined_player_id)
            await broadcast_personalized_room_state(room_code)
        if room_code is not None:
            websocket_manager.disconnect(room_code, websocket)
            connection_player_ids.pop(websocket, None)


async def close_connections_for_player(room_code: str, player_id: str) -> None:
    for connection in list(websocket_manager._room_connections.get(room_code, [])):
        if connection_player_ids.get(connection) != player_id:
            continue
        try:
            await connection.close()
        except Exception:
            pass
        websocket_manager.disconnect(room_code, connection)
        connection_player_ids.pop(connection, None)


async def broadcast_personalized_room_state(room_code: str) -> None:
    room = room_manager.get_room(room_code)
    if room is None:
        return
    connections = list(websocket_manager._room_connections.get(room_code, []))
    if not connections:
        return

    for connection in connections:
        viewer_id = connection_player_ids.get(connection)
        if viewer_id is None:
            continue
        payload = room_manager.build_room_view_for_player(room_code, viewer_id)
        try:
            ok = await websocket_manager.send_to(
                connection, {"event": "room_state_update", "payload": payload}
            )
            if not ok:
                websocket_manager.disconnect(room_code, connection)
                connection_player_ids.pop(connection, None)
        except Exception:
            websocket_manager.disconnect(room_code, connection)
            connection_player_ids.pop(connection, None)