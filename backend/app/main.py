from collections import defaultdict
from typing import DefaultDict

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .models import CreateRoomResponse
from .room_manager import RoomManager


app = FastAPI(title="Bunker API", version="0.1.0")
room_manager = RoomManager()
connection_player_ids: dict[WebSocket, str] = {}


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

    async def send_to(self, websocket: WebSocket, message: dict) -> None:
        await websocket.send_json(message)


websocket_manager = WebSocketManager()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/create_room", response_model=CreateRoomResponse)
async def create_room() -> CreateRoomResponse:
    room = room_manager.create_room()
    return CreateRoomResponse(room_code=room.room_code)


@app.websocket("/ws")
async def game_socket(websocket: WebSocket) -> None:
    room_code: str | None = None
    joined_player_id: str | None = None
    try:
        await websocket.accept()

        join_message = await websocket.receive_json()
        if join_message.get("action") != "join_room":
            await websocket.send_json({"event": "error", "message": "Сначала отправьте join_room"})
            await websocket.close()
            return

        join_room_code = str(join_message.get("room_code", "")).upper()
        name = str(join_message.get("name", ""))
        resume_raw = join_message.get("player_id")
        resume_id = str(resume_raw).strip() if resume_raw else ""

        room = room_manager.get_room(join_room_code)
        if room is None:
            await websocket.send_json({"event": "error", "message": "Комната не найдена"})
            await websocket.close()
            return

        try:
            room, player = room_manager.join_or_resume(join_room_code, name, resume_id or None)
        except ValueError as error:
            await websocket.send_json({"event": "error", "message": str(error)})
            await websocket.close()
            return

        room_code = join_room_code
        joined_player_id = player.id
        websocket_manager.register(room_code, websocket)
        connection_player_ids[websocket] = player.id

        await websocket.send_json({"event": "joined", "payload": {"player_id": player.id, "room_code": room_code}})
        await broadcast_personalized_room_state(room_code)

        while True:
            message = await websocket.receive_json()
            action = message.get("action")
            player_id = joined_player_id

            if action == "start_game":
                try:
                    room_manager.start_game(room_code, player_id)
                    await broadcast_personalized_room_state(room_code)
                except ValueError as error:
                    await websocket.send_json({"event": "error", "message": str(error)})
                continue

            if action == "reveal_stat":
                stat_name = str(message.get("stat_name", ""))
                try:
                    room_manager.reveal_stat(room_code, player_id, stat_name)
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
                    room_manager.kick_player(room_code, player_id, target_id)
                    await close_connections_for_player(room_code, target_id)
                    await broadcast_personalized_room_state(room_code)
                except ValueError as error:
                    await websocket.send_json({"event": "error", "message": str(error)})
                continue

            if action == "start_vote":
                target_raw = message.get("target_id")
                target_id = str(target_raw).strip() if target_raw else ""
                try:
                    room_manager.start_vote(room_code, player_id, target_id)
                    await broadcast_personalized_room_state(room_code)
                except ValueError as error:
                    await websocket.send_json({"event": "error", "message": str(error)})
                continue

            if action == "cast_vote":
                choice = str(message.get("vote", "")).lower()
                try:
                    room_manager.cast_vote(room_code, player_id, choice)
                    await broadcast_personalized_room_state(room_code)
                except ValueError as error:
                    await websocket.send_json({"event": "error", "message": str(error)})
                continue

            await websocket.send_json({"event": "error", "message": "Неизвестное действие"})
    except WebSocketDisconnect:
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
            await websocket_manager.send_to(connection, {"event": "room_state_update", "payload": payload})
        except Exception:
            websocket_manager.disconnect(room_code, connection)
            connection_player_ids.pop(connection, None)
