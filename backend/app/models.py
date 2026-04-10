from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


RoomStatus = Literal["lobby", "in_game", "finished"]


class PublicPlayer(BaseModel):
    id: str
    name: str = Field(min_length=1, max_length=32)
    is_host: bool = False


class GameRoom(BaseModel):
    room_code: str = Field(min_length=5, max_length=5)
    status: RoomStatus = "lobby"
    players: list[PublicPlayer] = Field(default_factory=list)


class CreateRoomResponse(BaseModel):
    room_code: str

