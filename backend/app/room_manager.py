from __future__ import annotations

import json
import random
import string
import uuid
from pathlib import Path
from typing import Dict, cast

from .models import GameRoom, PlayerStats, PublicPlayer
from .stat_keys import DATA_FILES, STAT_KEYS, STAT_KEY_SET, StatName


ROOM_CODE_LENGTH = 5
ROOM_CODE_ALPHABET = string.ascii_uppercase + string.digits

_FALLBACKS: dict[str, list[str]] = {
    "sex_age": ["М, 22", "Ж, 35", "М, 41", "Ж, 19", "М, 28", "Ж, 47", "М, 33", "Ж, 26", "М, 55", "Ж, 31", "М, 24", "Ж, 39"],
    "gender": ["Мужчина", "Женщина", "Небинарный", "Транс-мужчина", "Транс-женщина", "Агендер", "Другое"],
    "body_type": ["Худощавый", "Нормостеник", "Крепкий", "Плотный", "Высокий", "Низкий", "Атлетичный", "Хрупкий", "Широкоплечий"],
    "profession": ["Инженер", "Врач", "Повар", "Учитель", "Сварщик", "Программист", "Фермер", "Водитель", "Электрик", "Пожарный"],
    "health": ["Здоров", "Астма", "Аллергия", "Гипертония", "Диабет", "Близорукость", "Мигрень", "Идеально"],
    "hobby": ["Шахматы", "Рыбалка", "Гитара", "Бег", "Чтение", "Вязание", "Фотография", "Садоводство", "Настолки", "Кулинария"],
    "phobia": ["Высота", "Закрытое пространство", "Пауки", "Тьма", "Вода", "Толпа", "Клоуны", "Собаки", "Гром", "Кровь"],
    "large_inventory": ["Генератор", "Радиостанция", "Лодка", "Мотоцикл", "Сейф", "Телескоп", "Станок", "Пианино", "Морозильник"],
    "backpack": ["Аптечка", "Верёвка", "Фонарь", "Нож", "Компас", "Фильтр воды", "Спички", "Палатка", "Рация", "Мультитул"],
    "extra_info": ["Бывший военный", "Знает 3 языка", "Веган", "Курит", "Не пьёт", "Паникёр", "Хладнокровный", "Верующий", "Атеист"],
}


class RoomManager:
    def __init__(self) -> None:
        self.rooms: Dict[str, GameRoom] = {}
        data_dir = Path(__file__).resolve().parent.parent / "data"
        self._pools: dict[str, list[str]] = {}
        for key in STAT_KEYS:
            path = data_dir / DATA_FILES[key]
            self._pools[key] = self._load_data(path, _FALLBACKS[key])

    def create_room(self) -> GameRoom:
        room_code = self._generate_unique_room_code()
        room = GameRoom(room_code=room_code)
        self.rooms[room_code] = room
        return room

    def get_room(self, room_code: str) -> GameRoom | None:
        return self.rooms.get(room_code.upper())

    def add_player(self, room_code: str, name: str) -> tuple[GameRoom, PublicPlayer]:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")

        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Имя игрока не может быть пустым")

        player = PublicPlayer(
            id=uuid.uuid4().hex[:8],
            name=clean_name[:32],
            is_host=len(room.players) == 0,
        )
        room.players.append(player)
        return room, player

    def resume_player(self, room_code: str, name: str, player_id: str) -> tuple[GameRoom, PublicPlayer]:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")

        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Имя игрока не может быть пустым")

        pid = player_id.strip()
        for player in room.players:
            if player.id == pid and player.name == clean_name[:32]:
                return room, player

        raise ValueError("Сессия не найдена. Войдите заново.")

    def remove_player(self, room_code: str, player_id: str) -> GameRoom | None:
        room = self.get_room(room_code)
        if room is None:
            return None

        room.players = [player for player in room.players if player.id != player_id]
        if room.players:
            room.players[0].is_host = True
            for player in room.players[1:]:
                player.is_host = False
        return room

    def start_game(self, room_code: str, requester_id: str) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")
        if room.status != "lobby":
            raise ValueError("Игра уже начата")
        if len(room.players) < 2:
            raise ValueError("Нужно минимум 2 игрока")

        host = next((player for player in room.players if player.is_host), None)
        if host is None or host.id != requester_id:
            raise ValueError("Только хост может начать игру")

        count = len(room.players)
        for key in STAT_KEYS:
            if count > len(self._pools[key]):
                raise ValueError("Недостаточно карточек в колоде")

        samples = {key: random.sample(self._pools[key], count) for key in STAT_KEYS}

        for index, player in enumerate(room.players):
            stats_dict = {key: samples[key][index] for key in STAT_KEYS}
            player.stats = PlayerStats(**stats_dict)
            player.revealed_stats = []

        room.status = "in_game"
        return room

    def reveal_stat(self, room_code: str, player_id: str, stat_name: str) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")
        if room.status != "in_game":
            raise ValueError("Игра не начата")
        if stat_name not in STAT_KEY_SET:
            raise ValueError("Неизвестная характеристика")

        player = next((value for value in room.players if value.id == player_id), None)
        if player is None:
            raise ValueError("Игрок не найден")
        if player.stats is None:
            raise ValueError("У игрока нет характеристик")

        typed_stat_name = cast(StatName, stat_name)
        if typed_stat_name not in player.revealed_stats:
            player.revealed_stats.append(typed_stat_name)
        return room

    def build_room_view_for_player(self, room_code: str, viewer_id: str) -> dict:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")

        payload = room.model_dump()
        for player_payload in payload["players"]:
            is_self = player_payload["id"] == viewer_id
            stats = player_payload.get("stats")
            revealed_stats = set(player_payload.get("revealed_stats", []))
            if not stats:
                continue
            if is_self:
                continue
            for stat_key in list(stats.keys()):
                if stat_key not in revealed_stats:
                    stats[stat_key] = None
        return payload

    @staticmethod
    def _load_data(path: Path, fallback: list[str]) -> list[str]:
        if not path.exists():
            return fallback
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list) or len(data) == 0:
            return fallback
        return [str(item) for item in data]

    def _generate_unique_room_code(self) -> str:
        while True:
            code = "".join(random.choices(ROOM_CODE_ALPHABET, k=ROOM_CODE_LENGTH))
            if code not in self.rooms:
                return code
