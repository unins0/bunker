from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .models import CreateRoomResponse
from .room_manager import RoomManager
from collections import defaultdict
from typing import DefaultDict


app = FastAPI(title="Bunker API", version="0.1.0")
room_manager = RoomManager()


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
        for connection in stale_connections:
            self.disconnect(room_code, connection)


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
    player_id: str | None = None
    try:
        await websocket.accept()

        join_message = await websocket.receive_json()
        if join_message.get("action") != "join_room":
            await websocket.send_json({"event": "error", "message": "join_room action is required first"})
            await websocket.close()
            return

        join_room_code = str(join_message.get("room_code", "")).upper()
        name = str(join_message.get("name", ""))
        room = room_manager.get_room(join_room_code)
        if room is None:
            await websocket.send_json({"event": "error", "message": "Room not found"})
            await websocket.close()
            return

        try:
            room, player = room_manager.add_player(join_room_code, name)
        except ValueError as error:
            await websocket.send_json({"event": "error", "message": str(error)})
            await websocket.close()
            return

        room_code = join_room_code
        player_id = player.id
        websocket_manager.register(room_code, websocket)

        await websocket.send_json({"event": "joined", "payload": {"player_id": player.id, "room_code": room_code}})
        await websocket_manager.broadcast(
            room_code,
            {"event": "room_state_update", "payload": room.model_dump()},
        )

        while True:
            _ = await websocket.receive_json()
    except WebSocketDisconnect:
        if room_code is not None:
            websocket_manager.disconnect(room_code, websocket)
        if room_code is not None and player_id is not None:
            updated_room = room_manager.remove_player(room_code, player_id)
            if updated_room is not None:
                await websocket_manager.broadcast(
                    room_code,
                    {"event": "room_state_update", "payload": updated_room.model_dump()},
                )

