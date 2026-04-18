import json
import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import ValidationError

from .models import CreateRoomResponse, PlayerStats
from .room_manager import RoomManager
from .stat_keys import DATA_FILES, STAT_KEY_SET, validate_stat_key

router = APIRouter()

room_manager: RoomManager | None = None


def set_room_manager(rm: RoomManager) -> None:
    global room_manager
    room_manager = rm


@router.get("/")
async def root() -> dict[str, str]:
    return {"message": "bunker api", "version": "0.1.0"}


@router.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/api/create_room", response_model=CreateRoomResponse)
async def create_room() -> CreateRoomResponse:
    if room_manager is None:
        raise HTTPException(status_code=500, detail="Room manager not initialized")
    room = room_manager.create_room()
    return CreateRoomResponse(room_code=room.room_code)


@router.get("/api/stats/{stat_name}")
async def get_stat_file(stat_name: str) -> FileResponse:
    if room_manager is None:
        raise HTTPException(status_code=500, detail="Room manager not initialized")
    if not validate_stat_key(stat_name):
        raise HTTPException(status_code=404, detail=f"Unknown stat key: {stat_name}")
    filepath = room_manager.get_stat_file_path(stat_name)
    return FileResponse(filepath, media_type="application/json")


@router.post("/api/room/{room_code}/join")
async def join_room(room_code: str, body: dict) -> dict:
    if room_manager is None:
        raise HTTPException(status_code=500, detail="Room manager not initialized")
    name = str(body.get("name", "")).strip()[:32]
    try:
        room, player = room_manager.join_or_resume(room_code, name, None)
        return {"player_id": player.id, "room_code": room.room_code}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))