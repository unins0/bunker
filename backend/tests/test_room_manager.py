import pytest
from app.room_manager import RoomManager
from app.models import RoomStatus


def make_stats():
    return {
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


class TestRoomManager:
    def test_create_room(self, room_manager):
        room = room_manager.create_room()
        assert len(room.room_code) == 5
        assert room.status == RoomStatus.LOBBY

    def test_get_room(self, room_manager):
        room = room_manager.create_room()
        found = room_manager.get_room(room.room_code)
        assert found is not None
        assert found.room_code == room.room_code

    def test_get_nonexistent_room(self, room_manager):
        assert room_manager.get_room("ZZZZZ") is None

    def test_is_room_full(self, room_manager):
        code = room_manager.create_room().room_code
        assert not room_manager.is_room_full(code)

    def test_player_count(self, room_manager):
        code = room_manager.create_room().room_code
        assert room_manager.get_player_count(code) == 0

    def test_reset_room(self, room_manager):
        code = room_manager.create_room().room_code
        room_manager.add_player(code, "Alice")
        room = room_manager.reset_room(code)
        assert room is not None
        assert room.status == RoomStatus.LOBBY

    def test_delete_room(self, room_manager):
        code = room_manager.create_room().room_code
        room_manager.delete_room(code)
        assert room_manager.get_room(code) is None

    def test_add_player(self, room_manager):
        code = room_manager.create_room().room_code
        room, player = room_manager.add_player(code, "Alice")
        assert player.name == "Alice"
        assert player.is_host is True

    def test_add_player_not_host(self, room_manager):
        code = room_manager.create_room().room_code
        room_manager.add_player(code, "Alice")
        room, player = room_manager.add_player(code, "Bob")
        assert player.name == "Bob"
        assert player.is_host is False

    def test_remove_player(self, room_manager):
        code = room_manager.create_room().room_code
        _, player = room_manager.add_player(code, "Alice")
        room_manager.remove_player(code, player.id)
        assert room_manager.get_player_count(code) == 0

    def test_remove_nonexistent_player(self, room_manager):
        code = room_manager.create_room().room_code
        room_manager.remove_player(code, "nonexistent")
        assert room_manager.get_player_count(code) == 0