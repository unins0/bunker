from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from .stat_keys import StatName


RoomStatus = Literal["lobby", "in_game", "finished"]


class PlayerStats(BaseModel):
    sex_age: str
    gender: str
    body_type: str
    profession: str
    health: str
    hobby: str
    phobia: str
    large_inventory: str
    backpack: str
    extra_info: str


class PublicPlayer(BaseModel):
    id: str
    name: str = Field(min_length=1, max_length=32)
    is_host: bool = False
    revealed_stats: list[StatName] = Field(default_factory=list)
    stats: PlayerStats | None = None


class GameRoom(BaseModel):
    room_code: str = Field(min_length=5, max_length=5)
    status: RoomStatus = "lobby"
    players: list[PublicPlayer] = Field(default_factory=list)


class CreateRoomResponse(BaseModel):
    room_code: str
