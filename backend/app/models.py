from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

from .stat_keys import StatName


class RoomStatus(str, Enum):
    LOBBY = "lobby"
    IN_GAME = "in_game"
    FINISHED = "finished"


class PresenceStatus(str, Enum):
    ONLINE = "online"
    DISCONNECTED = "disconnected"
    LEFT = "left"
    KICKED = "kicked"


class PlayerStats(BaseModel):
    sex_age: str | None = None
    gender: str | None = None
    body_type: str | None = None
    profession: str | None = None
    health: str | None = None
    hobby: str | None = None
    phobia: str | None = None
    large_inventory: str | None = None
    backpack: str | None = None
    extra_info: str | None = None


class PublicPlayer(BaseModel):
    id: str
    name: str = Field(min_length=1, max_length=32)
    is_host: bool = False
    presence: PresenceStatus = PresenceStatus.ONLINE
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
    lang: str = Field(default="ru", max_length=2)
    status: RoomStatus = RoomStatus.LOBBY
    players: list[PublicPlayer] = Field(default_factory=list)
    active_vote: ActiveVote | None = None


class CreateRoomResponse(BaseModel):
    room_code: str