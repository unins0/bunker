import json
import os

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import ValidationError

from .i18n import DEFAULT_LANG, get_messages
from .models import CreateRoomResponse, PlayerStats
from .room_manager import RoomManager
from .stat_keys import STAT_KEY_SET, DATA_FILES, validate_stat_key

router = APIRouter()

room_manager: RoomManager | None = None


def set_room_manager(rm: RoomManager) -> None:
    global room_manager
    room_manager = rm


def _get_lang(request: Request) -> str:
    """Extract language from query param, header, or default."""
    lang = None
    if hasattr(request, "query_params"):
        lang = request.query_params.get("lang")
    if not lang:
        try:
            lang = request.headers.get("Accept-Language", "").split(",")[0].split("-")[0]
        except Exception:
            lang = None
    if lang not in ("en", "ru"):
        lang = DEFAULT_LANG
    return lang


@router.get("/")
async def root() -> dict[str, str]:
    return {"message": "bunker api", "version": "0.1.0"}


@router.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/api/create_room", response_model=CreateRoomResponse)
async def create_room(request: Request, body: dict | None = None) -> CreateRoomResponse:
    if room_manager is None:
        raise HTTPException(status_code=500, detail="Room manager not initialized")
    lang = None
    if body:
        lang = body.get("lang")
        if lang not in ("en", "ru"):
            lang = None
    room = room_manager.create_room(lang)
    return CreateRoomResponse(room_code=room.room_code)


@router.get("/api/stats/{stat_name}")
async def get_stat_file(stat_name: str, request: Request) -> FileResponse:
    if room_manager is None:
        raise HTTPException(status_code=500, detail="Room manager not initialized")
    lang = _get_lang(request)
    if not validate_stat_key(stat_name):
        msg = get_messages(lang)
        raise HTTPException(status_code=404, detail=msg.unknown_stat_key)
    filepath = room_manager.get_stat_file_path(stat_name, lang)
    return FileResponse(filepath, media_type="application/json")


@router.post("/api/room/{room_code}/join")
async def join_room(room_code: str, request: Request, body: dict) -> dict:
    if room_manager is None:
        raise HTTPException(status_code=500, detail="Room manager not initialized")
    lang = body.get("lang") if isinstance(body, dict) else None
    if lang not in ("en", "ru"):
        lang = _get_lang(request)
    name = str(body.get("name", "")).strip()[:32] if isinstance(body, dict) else ""
    try:
        room, player = room_manager.join_or_resume(room_code, name, None, lang)
        return {"player_id": player.id, "room_code": room.room_code}
    except ValueError as e:
        msg = get_messages(lang)
        if "not found" in str(e).lower() or "not found" in msg.room_not_found.lower():
            raise HTTPException(status_code=404, detail=str(e))
        if "empty" in str(e).lower() or "empty" in msg.player_name_empty.lower():
            raise HTTPException(status_code=400, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))