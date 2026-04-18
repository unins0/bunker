import pytest
from pydantic import ValidationError
from app.models import (
    PlayerStats,
    PublicPlayer,
    ActiveVote,
    GameRoom,
    RoomStatus,
    PresenceStatus,
)


class TestPlayerStats:
    def test_full_stats(self, player_stats_valid):
        stats = PlayerStats(**player_stats_valid)
        assert stats.sex_age == player_stats_valid["sex_age"]
        assert stats.gender == player_stats_valid["gender"]

    def test_all_optional(self):
        stats = PlayerStats()
        assert stats.sex_age is None
        assert stats.gender is None

    def test_extra_fields_stripped(self):
        stats = PlayerStats(**{"sex_age": "M, 25", "gender": "Male"})
        assert not hasattr(stats, "unknown_field")

    def test_partial_stats(self):
        stats = PlayerStats(sex_age="M, 25")
        assert stats.sex_age == "M, 25"
        assert stats.gender is None


class TestGameRoom:
    def test_default_status(self):
        room = GameRoom(room_code="AAAAA")
        assert room.status == RoomStatus.LOBBY
        assert len(room.players) == 0


class TestEnums:
    def test_room_status_values(self):
        assert RoomStatus.LOBBY.value == "lobby"
        assert RoomStatus.IN_GAME.value == "in_game"
        assert RoomStatus.FINISHED.value == "finished"

    def test_presence_status_values(self):
        assert PresenceStatus.ONLINE.value == "online"
        assert PresenceStatus.DISCONNECTED.value == "disconnected"
        assert PresenceStatus.LEFT.value == "left"
        assert PresenceStatus.KICKED.value == "kicked"