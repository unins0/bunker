"""Tests for bunker/backend/app/models.py"""

import pytest
from pydantic import ValidationError
from app.models import (
    PlayerStats,
    PublicPlayer,
    ActiveVote,
    GameRoom,
    CreateRoomResponse,
    RoomStatus,
    PresenceStatus,
)


# ---------------------------------------------------------------------------
# PlayerStats
# ---------------------------------------------------------------------------

class TestPlayerStats:
    def test_valid_full_stats(self, player_stats_valid):
        stats = PlayerStats(**player_stats_valid)
        assert stats.sex_age == player_stats_valid["sex_age"]
        assert stats.gender == player_stats_valid["gender"]
        assert stats.profession == player_stats_valid["profession"]

    def test_all_fields_optional_individually(self):
        # Every field has a default, so empty dict should not raise
        stats = PlayerStats()
        assert stats.sex_age is None
        assert stats.gender is None

    def test_extra_fields_stripped(self):
        stats = PlayerStats(**{"sex_age": "М, 25", "unknown_field": "value"})
        assert not hasattr(stats, "unknown_field")

    def test_field_types_are_strings_or_none(self, player_stats_valid):
        stats = PlayerStats(**player_stats_valid)
        for field in ["sex_age", "gender", "body_type", "profession",
                      "health", "hobby", "phobia", "large_inventory",
                      "backpack", "extra_info"]:
            value = getattr(stats, field)
            assert value is None or isinstance(value, str)


# ---------------------------------------------------------------------------
# PublicPlayer
# ---------------------------------------------------------------------------

class TestPublicPlayer:
    def test_valid_public_player(self):
        player = PublicPlayer(
            id="player-1",
            name="Test Player",
            stats=PlayerStats(sex_age="М, 25"),
            status=PresenceStatus.online,
        )
        assert player.id == "player-1"
        assert player.name == "Test Player"
        assert player.status == "online"

    def test_public_player_defaults_to_online(self):
        player = PublicPlayer(id="p1", name="A", stats=PlayerStats())
        assert player.status == PresenceStatus.online

    def test_public_player_rejects_invalid_status(self):
        with pytest.raises(ValidationError):
            PublicPlayer(id="p1", name="A", stats=PlayerStats(), status="invalid")


# ---------------------------------------------------------------------------
# ActiveVote
# ---------------------------------------------------------------------------

class TestActiveVote:
    def test_valid_vote(self):
        vote = ActiveVote(
            from_player_id="p1",
            to_player_id="p2",
            vote_type="exclude",
        )
        assert vote.from_player_id == "p1"
        assert vote.to_player_id == "p2"

    def test_vote_type_restricted(self):
        with pytest.raises(ValidationError):
            ActiveVote(from_player_id="p1", to_player_id="p2", vote_type="banish")

    def test_optional_reason_field(self):
        vote = ActiveVote(
            from_player_id="p1",
            to_player_id="p2",
            vote_type="exclude",
            reason="Подозрительное поведение",
        )
        assert vote.reason == "Подозрительное поведение"


# ---------------------------------------------------------------------------
# GameRoom
# ---------------------------------------------------------------------------

class TestGameRoom:
    def test_valid_room_minimal(self):
        room = GameRoom()
        assert room.status == RoomStatus.lobby
        assert room.players == {}
        assert room.votes == []

    def test_room_code_format(self):
        import string
        room = GameRoom()
        assert len(room.code) == 5
        assert all(c in string.ascii_uppercase + string.digits for c in room.code)

    def test_room_codes_are_unique_per_instance(self):
        import time
        codes = set()
        for _ in range(100):
            r = GameRoom()
            assert r.code not in codes
            codes.add(r.code)

    def test_room_status_transitions(self):
        room = GameRoom()
        room.status = RoomStatus.in_game
        assert room.status == "in_game"
        room.status = RoomStatus.finished
        assert room.status == "finished"

    def test_votes_default_empty(self):
        room = GameRoom()
        assert room.votes == []
        assert isinstance(room.votes, list)

    def test_bunker_category_default_empty(self):
        room = GameRoom()
        assert room.bunker_category is None

    def test_occupied_categories_default_empty(self):
        room = GameRoom()
        assert room.occupied_categories == {}


# ---------------------------------------------------------------------------
# CreateRoomResponse
# ---------------------------------------------------------------------------

class TestCreateRoomResponse:
    def test_valid_response(self):
        resp = CreateRoomResponse(room_code="ABC12")
        assert resp.room_code == "ABC12"

    def test_room_code_uppercase(self):
        resp = CreateRoomResponse(room_code="abc12")
        assert resp.room_code == "ABC12"


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class TestEnums:
    def test_room_status_values(self):
        assert "lobby" in RoomStatus.__members__.values()
        assert "in_game" in RoomStatus.__members__.values()
        assert "finished" in RoomStatus.__members__.values()

    def test_presence_status_values(self):
        assert "online" in PresenceStatus.__members__.values()
        assert "disconnected" in PresenceStatus.__members__.values()
        assert "left" in PresenceStatus.__members__.values()
        assert "kicked" in PresenceStatus.__members__.values()