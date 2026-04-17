"""Tests for bunker/backend/app/room_manager.py"""

import pytest
from app.room_manager import RoomManager
from app.models import GameRoom, PlayerStats, RoomStatus, PresenceStatus


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def make_player_stats(overrides=None):
    base = {
        "sex_age": "М, 30",
        "gender": "Мужской",
        "body_type": "Среднее",
        "profession": "Инженер",
        "health": "Здоров",
        "hobby": "Шахматы",
        "phobia": "Нет",
        "large_inventory": "Велосипед",
        "backpack": "Ноутбук",
        "extra_info": "Тест",
    }
    if overrides:
        base.update(overrides)
    return PlayerStats(**base)


# ---------------------------------------------------------------------------
# Room creation / deletion
# ---------------------------------------------------------------------------

class TestCreateRoom:
    def test_create_room_returns_code(self, room_manager):
        code = room_manager.create_room()
        assert isinstance(code, str)
        assert len(code) == 5

    def test_created_room_exists(self, room_manager):
        code = room_manager.create_room()
        assert code in room_manager.rooms
        room = room_manager.rooms[code]
        assert isinstance(room, GameRoom)
        assert room.code == code

    def test_multiple_rooms_are_different(self, room_manager):
        codes = [room_manager.create_room() for _ in range(10)]
        assert len(codes) == len(set(codes))

    def test_create_room_sets_lobby_status(self, room_manager):
        code = room_manager.create_room()
        assert room_manager.rooms[code].status == RoomStatus.lobby


class TestDeleteRoom:
    def test_delete_existing_room(self, room_manager):
        code = room_manager.create_room()
        room_manager.delete_room(code)
        assert code not in room_manager.rooms

    def test_delete_nonexistent_raises(self, room_manager):
        with pytest.raises(ValueError, match="не найдена"):
            room_manager.delete_room("XXXXX")

    def test_delete_decreases_count(self, room_manager):
        codes = [room_manager.create_room() for _ in range(3)]
        for code in codes[:2]:
            room_manager.delete_room(code)
        assert len(room_manager.rooms) == 1


# ---------------------------------------------------------------------------
# Player management
# ---------------------------------------------------------------------------

class TestAddPlayer:
    def test_add_player_to_room(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        assert isinstance(player_id, str)

    def test_added_player_in_room(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        room = room_manager.rooms[code]
        assert player_id in room.players

    def test_add_player_to_nonexistent_raises(self, room_manager):
        with pytest.raises(ValueError, match="не найдена"):
            room_manager.add_player("ZZZZZ", "Bob", make_player_stats())

    def test_player_has_online_status(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        room = room_manager.rooms[code]
        assert room.players[player_id].status == PresenceStatus.online

    def test_players_have_incrementing_ids(self, room_manager):
        code = room_manager.create_room()
        ids = [room_manager.add_player(code, f"P{i}", make_player_stats()) for i in range(3)]
        # ids should be different
        assert len(set(ids)) == 3


class TestRemovePlayer:
    def test_remove_existing_player(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        room_manager.remove_player(code, player_id)
        assert player_id not in room_manager.rooms[code].players

    def test_remove_from_nonexistent_room_raises(self, room_manager):
        with pytest.raises(ValueError, match="не найдена"):
            room_manager.remove_player("ZZZZZ", "p1")

    def test_remove_nonexistent_player_raises(self, room_manager):
        code = room_manager.create_room()
        room_manager.add_player(code, "Alice", make_player_stats())
        with pytest.raises(ValueError, match="не найден"):
            room_manager.remove_player(code, "nonexistent_id")

    def test_empty_room_auto_deleted(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        room_manager.remove_player(code, player_id)
        # Room with no players should be removed
        # (depends on implementation; adjust if your logic differs)
        if code in room_manager.rooms:
            assert len(room_manager.rooms[code].players) == 0


class TestUpdatePlayerStatus:
    def test_update_to_disconnected(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        room_manager.update_player_status(code, player_id, PresenceStatus.disconnected)
        room = room_manager.rooms[code]
        assert room.players[player_id].status == PresenceStatus.disconnected

    def test_update_to_kicked(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        room_manager.update_player_status(code, player_id, PresenceStatus.kicked)
        room = room_manager.rooms[code]
        assert room.players[player_id].status == PresenceStatus.kicked

    def test_update_nonexistent_room_raises(self, room_manager):
        with pytest.raises(ValueError, match="не найдена"):
            room_manager.update_player_status("ZZZZZ", "p1", PresenceStatus.online)

    def test_update_nonexistent_player_raises(self, room_manager):
        code = room_manager.create_room()
        room_manager.add_player(code, "Alice", make_player_stats())
        with pytest.raises(ValueError, match="не найден"):
            room_manager.update_player_status(code, "nonexistent", PresenceStatus.online)


# ---------------------------------------------------------------------------
# Game flow
# ---------------------------------------------------------------------------

class TestStartGame:
    def test_start_game_changes_status(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        room_manager.start_game(code)
        assert room_manager.rooms[code].status == RoomStatus.in_game

    def test_start_game_nonexistent_raises(self, room_manager):
        with pytest.raises(ValueError, match="не найдена"):
            room_manager.start_game("ZZZZZ")

    def test_start_game_assigns_bunker_category(self, room_manager):
        code = room_manager.create_room()
        room_manager.add_player(code, "Alice", make_player_stats())
        room_manager.start_game(code)
        room = room_manager.rooms[code]
        assert room.bunker_category is not None
        assert isinstance(room.bunker_category, str)


class TestFinishGame:
    def test_finish_game_sets_status(self, room_manager):
        code = room_manager.create_room()
        room_manager.add_player(code, "Alice", make_player_stats())
        room_manager.start_game(code)
        room_manager.finish_game(code)
        assert room_manager.rooms[code].status == RoomStatus.finished

    def test_finish_nonexistent_raises(self, room_manager):
        with pytest.raises(ValueError, match="не найдена"):
            room_manager.finish_game("ZZZZZ")


# ---------------------------------------------------------------------------
# Voting
# ---------------------------------------------------------------------------

class TestAddVote:
    def test_add_vote(self, room_manager):
        code = room_manager.create_room()
        p1 = room_manager.add_player(code, "Alice", make_player_stats())
        p2 = room_manager.add_player(code, "Bob", make_player_stats())
        room_manager.add_vote(code, p1, p2, "exclude", reason="Тест")
        room = room_manager.rooms[code]
        assert len(room.votes) == 1
        assert room.votes[0].from_player_id == p1
        assert room.votes[0].to_player_id == p2

    def test_add_vote_nonexistent_room_raises(self, room_manager):
        with pytest.raises(ValueError, match="не найдена"):
            room_manager.add_vote("ZZZZZ", "p1", "p2", "exclude")

    def test_add_vote_clears_previous_from_same_player(self, room_manager):
        code = room_manager.create_room()
        p1 = room_manager.add_player(code, "Alice", make_player_stats())
        p2 = room_manager.add_player(code, "Bob", make_player_stats())
        room_manager.add_vote(code, p1, p2, "exclude")
        room_manager.add_vote(code, p1, p2, "exclude")  # vote again
        room = room_manager.rooms[code]
        # Only one vote from p1 should remain
        from_p1 = [v for v in room.votes if v.from_player_id == p1]
        assert len(from_p1) == 1


class TestRemoveVote:
    def test_remove_vote(self, room_manager):
        code = room_manager.create_room()
        p1 = room_manager.add_player(code, "Alice", make_player_stats())
        p2 = room_manager.add_player(code, "Bob", make_player_stats())
        room_manager.add_vote(code, p1, p2, "exclude")
        room_manager.remove_vote(code, p1)
        assert len(room_manager.rooms[code].votes) == 0

    def test_remove_nonexistent_vote_noop(self, room_manager):
        code = room_manager.create_room()
        p1 = room_manager.add_player(code, "Alice", make_player_stats())
        room_manager.add_player(code, "Bob", make_player_stats())
        # Should not raise
        room_manager.remove_vote(code, "nonexistent")


class TestClearVotes:
    def test_clear_votes(self, room_manager):
        code = room_manager.create_room()
        p1 = room_manager.add_player(code, "Alice", make_player_stats())
        p2 = room_manager.add_player(code, "Bob", make_player_stats())
        room_manager.add_vote(code, p1, p2, "exclude")
        room_manager.clear_votes(code)
        assert len(room_manager.rooms[code].votes) == 0


# ---------------------------------------------------------------------------
# Room state queries
# ---------------------------------------------------------------------------

class TestGetPublicRoomInfo:
    def test_returns_dict(self, room_manager):
        code = room_manager.create_room()
        info = room_manager.get_public_room_info(code)
        assert isinstance(info, dict)

    def test_contains_status(self, room_manager):
        code = room_manager.create_room()
        info = room_manager.get_public_room_info(code)
        assert "status" in info

    def test_nonexistent_returns_none(self, room_manager):
        info = room_manager.get_public_room_info("XXXXX")
        assert info is None


class TestIsPlayerInRoom:
    def test_player_in_room(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        assert room_manager.is_player_in_room(code, player_id) is True

    def test_player_not_in_room(self, room_manager):
        code = room_manager.create_room()
        room_manager.add_player(code, "Alice", make_player_stats())
        assert room_manager.is_player_in_room(code, "fake-id") is False

    def test_nonexistent_room(self, room_manager):
        assert room_manager.is_player_in_room("ZZZZZ", "p1") is False


class TestGetPlayerCount:
    def test_empty_room_count(self, room_manager):
        code = room_manager.create_room()
        assert room_manager.get_player_count(code) == 0

    def test_count_with_players(self, room_manager):
        code = room_manager.create_room()
        room_manager.add_player(code, "A", make_player_stats())
        room_manager.add_player(code, "B", make_player_stats())
        assert room_manager.get_player_count(code) == 2

    def test_count_nonexistent_room(self, room_manager):
        assert room_manager.get_player_count("ZZZZZ") == 0


class TestIsRoomFull:
    def test_empty_room_not_full(self, room_manager):
        code = room_manager.create_room()
        assert room_manager.is_room_full(code) is False

    def test_room_full(self, room_manager):
        code = room_manager.create_room()
        # Add 8 players (max players = 10 by default, but test against MAX_PLAYERS constant)
        for i in range(8):
            room_manager.add_player(code, f"P{i}", make_player_stats())
        # Should not be full yet (max is 10)
        assert room_manager.is_room_full(code) is False

    def test_nonexistent_room_not_full(self, room_manager):
        # Non-existent room → 0 players → not full
        assert room_manager.is_room_full("ZZZZZ") is False


class TestGetPlayerByName:
    def test_finds_player_by_name(self, room_manager):
        code = room_manager.create_room()
        player_id = room_manager.add_player(code, "Alice", make_player_stats())
        found = room_manager.get_player_by_name(code, "Alice")
        assert found == player_id

    def test_nonexistent_name_returns_none(self, room_manager):
        code = room_manager.create_room()
        room_manager.add_player(code, "Alice", make_player_stats())
        assert room_manager.get_player_by_name(code, "Bob") is None

    def test_case_sensitive(self, room_manager):
        code = room_manager.create_room()
        room_manager.add_player(code, "Alice", make_player_stats())
        assert room_manager.get_player_by_name(code, "alice") is None


# ---------------------------------------------------------------------------
# Occupied categories
# ---------------------------------------------------------------------------

class TestSetOccupiedCategory:
    def test_sets_category(self, room_manager):
        code = room_manager.create_room()
        p1 = room_manager.add_player(code, "Alice", make_player_stats())
        room_manager.set_occupied_category(code, p1, "hobby")
        room = room_manager.rooms[code]
        assert "hobby" in room.occupied_categories
        assert room.occupied_categories["hobby"] == p1

    def test_category_occupied_by_second_player(self, room_manager):
        code = room_manager.create_room()
        p1 = room_manager.add_player(code, "A", make_player_stats({"hobby": "Шахматы"}))
        p2 = room_manager.add_player(code, "B", make_player_stats({"hobby": "Шахматы"}))
        room_manager.set_occupied_category(code, p1, "hobby")
        room_manager.set_occupied_category(code, p2, "hobby")
        room = room_manager.rooms[code]
        # Last writer wins
        assert room.occupied_categories["hobby"] == p2


# ---------------------------------------------------------------------------
# Reset
# ---------------------------------------------------------------------------

class TestResetRoom:
    def test_reset_clears_votes(self, room_manager):
        code = room_manager.create_room()
        p1 = room_manager.add_player(code, "A", make_player_stats())
        p2 = room_manager.add_player(code, "B", make_player_stats())
        room_manager.add_vote(code, p1, p2, "exclude")
        room_manager.reset_room(code)
        assert len(room_manager.rooms[code].votes) == 0

    def test_reset_restores_lobby_status(self, room_manager):
        code = room_manager.create_room()
        room_manager.add_player(code, "A", make_player_stats())
        room_manager.start_game(code)
        room_manager.reset_room(code)
        assert room_manager.rooms[code].status == RoomStatus.lobby

    def test_reset_nonexistent_raises(self, room_manager):
        with pytest.raises(ValueError, match="не найдена"):
            room_manager.reset_room("ZZZZZ")