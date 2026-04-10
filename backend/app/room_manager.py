from __future__ import annotations

import random
import string
import uuid
from typing import Dict

from app.models import GameRoom, PublicPlayer


ROOM_CODE_LENGTH = 5
ROOM_CODE_ALPHABET = string.ascii_uppercase + string.digits


class RoomManager:
    def __init__(self) -> None:
        self.rooms: Dict[str, GameRoom] = {}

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

    def _generate_unique_room_code(self) -> str:
        while True:
            code = "".join(random.choices(ROOM_CODE_ALPHABET, k=ROOM_CODE_LENGTH))
            if code not in self.rooms:
                return code

