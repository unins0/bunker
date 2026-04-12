from __future__ import annotations

import json
import random
import string
import uuid
from pathlib import Path
from typing import Dict, Literal, cast

from .models import ActiveVote, GameRoom, PlayerStats, PublicPlayer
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

    def join_or_resume(self, room_code: str, name: str, resume_id: str | None) -> tuple[GameRoom, PublicPlayer]:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")

        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Имя игрока не может быть пустым")

        short_name = clean_name[:32]

        if resume_id and resume_id.strip():
            return self.resume_player(room_code, clean_name, resume_id.strip())

        for player in room.players:
            if player.name != short_name:
                continue
            if player.presence == "online":
                raise ValueError("Этот ник уже занят игроком в сети")
            if player.presence in ("disconnected", "left"):
                player.presence = "online"
                return room, player
            if player.presence == "kicked":
                raise ValueError("Вход в комнату для этого ника закрыт")

        return self.add_player(room_code, clean_name)

    def add_player(self, room_code: str, name: str) -> tuple[GameRoom, PublicPlayer]:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")

        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Имя игрока не может быть пустым")

        short_name = clean_name[:32]
        if any(p.name == short_name and p.presence == "online" for p in room.players):
            raise ValueError("Этот ник уже занят игроком в сети")

        player = PublicPlayer(
            id=uuid.uuid4().hex[:8],
            name=short_name,
            is_host=len(room.players) == 0,
            presence="online",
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
                if player.presence == "kicked":
                    raise ValueError("Вход в комнату для этого ника закрыт")
                player.presence = "online"
                return room, player

        raise ValueError("Сессия не найдена. Проверьте ник или войдите как новый игрок.")

    def mark_disconnected(self, room_code: str, player_id: str) -> GameRoom | None:
        room = self.get_room(room_code)
        if room is None:
            return None
        player = next((p for p in room.players if p.id == player_id), None)
        if player is None:
            return room
        if player.presence in ("kicked", "left"):
            return room
        if player.presence == "online":
            player.presence = "disconnected"
        return room

    def mark_left(self, room_code: str, player_id: str) -> GameRoom | None:
        room = self.get_room(room_code)
        if room is None:
            return None
        player = next((p for p in room.players if p.id == player_id), None)
        if player is None:
            return room
        player.presence = "left"
        if player.is_host:
            player.is_host = False
            self._assign_host(room, exclude_id=player_id)
        return room

    def kick_player(self, room_code: str, requester_id: str, target_id: str) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")
        host = next((p for p in room.players if p.is_host), None)
        if host is None or host.id != requester_id:
            raise ValueError("Только хост может исключить игрока")
        if target_id == requester_id:
            raise ValueError("Нельзя исключить себя")
        target = next((p for p in room.players if p.id == target_id), None)
        if target is None:
            raise ValueError("Игрок не найден")
        target.presence = "kicked"
        if room.active_vote and room.active_vote.target_id == target_id:
            room.active_vote = None
        return room

    def start_vote(self, room_code: str, requester_id: str, target_id: str) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")
        if room.status != "in_game":
            raise ValueError("Голосование доступно только во время игры")
        host = next((p for p in room.players if p.is_host), None)
        if host is None or host.id != requester_id:
            raise ValueError("Только хост может начать голосование")
        target = next((p for p in room.players if p.id == target_id), None)
        if target is None:
            raise ValueError("Игрок не найден")
        if target.is_observer:
            raise ValueError("Нельзя голосовать за наблюдателя")
        if target.presence != "online":
            raise ValueError("Нельзя голосовать за игрока без соединения")
        if target_id == requester_id:
            raise ValueError("Нельзя начать голосование против себя")

        eligible = [
            p.id for p in room.players if p.id != target_id and p.presence == "online" and not p.is_observer
        ]

        if len(eligible) == 0:
            raise ValueError("Нет игроков, которые могут голосовать")

        room.active_vote = ActiveVote(target_id=target_id, eligible_voter_ids=eligible, votes={})
        return room

    def cast_vote(self, room_code: str, voter_id: str, choice: str) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")
        vote = room.active_vote
        if vote is None:
            raise ValueError("Сейчас нет голосования")

        if voter_id not in vote.eligible_voter_ids:
            raise ValueError("Вы не участвуете в этом голосовании")

        if voter_id == vote.target_id:
            raise ValueError("Цель голосования не голосует")

        if choice not in ("yes", "no"):
            raise ValueError("Некорректный голос")

        vote.votes[voter_id] = cast(Literal["yes", "no"], choice)

        if len(vote.votes) >= len(vote.eligible_voter_ids):
            self._finish_vote(room)
        return room

    def _finish_vote(self, room: GameRoom) -> None:
        vote = room.active_vote
        if vote is None:
            return
        yes_count = sum(1 for v in vote.votes.values() if v == "yes")
        no_count = sum(1 for v in vote.votes.values() if v == "no")
        target = next((p for p in room.players if p.id == vote.target_id), None)
        if target is not None and yes_count > no_count:
            for key in STAT_KEYS:
                typed = cast(StatName, key)
                if typed not in target.revealed_stats:
                    target.revealed_stats.append(typed)
            target.is_observer = True
        room.active_vote = None

    def start_game(self, room_code: str, requester_id: str) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Комната не найдена")
        if room.status != "lobby":
            raise ValueError("Игра уже начата")

        online_players = [p for p in room.players if p.presence == "online" and not p.is_observer]
        if len(online_players) < 2:
            raise ValueError("Нужно минимум 2 игрока в сети")

        host = next((player for player in room.players if player.is_host), None)
        if host is None or host.id != requester_id:
            raise ValueError("Только хост может начать игру")
        if host.presence != "online" or host.is_observer:
            raise ValueError("Хост должен быть в сети")

        for p in room.players:
            p.is_observer = False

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
        room.active_vote = None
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
        if player.is_observer:
            raise ValueError("Наблюдатель не может раскрывать характеристики")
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
            if player_payload.get("is_observer"):
                continue
            for stat_key in list(stats.keys()):
                if stat_key not in revealed_stats:
                    stats[stat_key] = None
        return payload

    def _assign_host(self, room: GameRoom, exclude_id: str | None = None) -> None:
        for player in room.players:
            if player.id != exclude_id and player.presence == "online":
                player.is_host = True
                for other in room.players:
                    if other.id != player.id:
                        other.is_host = False
                return
        for player in room.players:
            if player.id != exclude_id:
                player.is_host = True
                for other in room.players:
                    if other.id != player.id:
                        other.is_host = False
                return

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
