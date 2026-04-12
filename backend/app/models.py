from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


RoomStatus = Literal["lobby", "in_game", "finished"]
StatName = Literal["profession", "phobia", "item", "health"]


class PlayerStats(BaseModel):
    profession: str
    phobia: str
    item: str
    health: str


class PublicPlayer(BaseModel):
    id: str
    name: str = Field(min_length=1, max_length=32)
    is_host: bool = False
    is_kicked: bool = False
    revealed_stats: list[StatName] = Field(default_factory=list)
    stats: PlayerStats | None = None


class GameRoom(BaseModel):
    room_code: str = Field(min_length=5, max_length=5)
    status: RoomStatus = "lobby"
    players: list[PublicPlayer] = Field(default_factory=list)
    votes: dict[str, dict[str, str]] = Field(default_factory=dict)


class CreateRoomResponse(BaseModel):
    room_code: str

