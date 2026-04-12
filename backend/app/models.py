from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from .stat_keys import StatName


RoomStatus = Literal["lobby", "in_game", "finished"]

PresenceStatus = Literal["online", "disconnected", "left", "kicked"]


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
    presence: PresenceStatus = "online"
    is_observer: bool = False
    revealed_stats: list[StatName] = Field(default_factory=list)
    stats: PlayerStats | None = None


class ActiveVote(BaseModel):
    candidates: list[str]
    current_index: int = 0
    results: dict[str, int] = Field(default_factory=dict)
    eligible_voter_ids: list[str]
    votes: dict[str, Literal["yes", "no"]] = Field(default_factory=dict)


class GameRoom(BaseModel):
    room_code: str = Field(min_length=5, max_length=5)
    status: RoomStatus = "lobby"
    players: list[PublicPlayer] = Field(default_factory=list)
    active_vote: ActiveVote | None = None


class CreateRoomResponse(BaseModel):
    room_code: str
