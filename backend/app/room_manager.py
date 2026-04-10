from __future__ import annotations

import random
import string
from typing import Dict

from app.models import GameRoom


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

    def _generate_unique_room_code(self) -> str:
        while True:
            code = "".join(random.choices(ROOM_CODE_ALPHABET, k=ROOM_CODE_LENGTH))
            if code not in self.rooms:
                return code

