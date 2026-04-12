from __future__ import annotations

import json
import random
import string
import uuid
from pathlib import Path
from typing import Dict, cast

from .models import GameRoom, PlayerStats, PublicPlayer, StatName


ROOM_CODE_LENGTH = 5
ROOM_CODE_ALPHABET = string.ascii_uppercase + string.digits


class RoomManager:
    def __init__(self) -> None:
        self.rooms: Dict[str, GameRoom] = {}
        data_dir = Path(__file__).resolve().parent.parent / "data"
        self.professions = self._load_data(data_dir / "professions.json", ["Engineer", "Medic", "Mechanic", "Farmer"])
        self.phobias = self._load_data(data_dir / "phobias.json", ["Claustrophobia", "Acrophobia", "Nyctophobia", "Arachnophobia"])
        self.items = self._load_data(data_dir / "items.json", ["First aid kit", "Water purifier", "Radio", "Toolbox"])
        self.health_facts = self._load_data(data_dir / "health.json", ["Perfect health", "Mild asthma", "Strong stamina", "Back pain"])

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
            raise ValueError("Room not found")

        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Player name cannot be empty")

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

    def start_game(self, room_code: str, requester_id: str) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Room not found")
        if room.status != "lobby":
            raise ValueError("Game already started")
        if len(room.players) < 2:
            raise ValueError("At least 2 players are required")

        host = next((player for player in room.players if player.is_host), None)
        if host is None or host.id != requester_id:
            raise ValueError("Only host can start game")

        count = len(room.players)
        if count > len(self.professions) or count > len(self.phobias) or count > len(self.items) or count > len(self.health_facts):
            raise ValueError("Not enough data cards")

        professions = random.sample(self.professions, count)
        phobias = random.sample(self.phobias, count)
        items = random.sample(self.items, count)
        health_facts = random.sample(self.health_facts, count)

        for index, player in enumerate(room.players):
            player.stats = PlayerStats(
                profession=professions[index],
                phobia=phobias[index],
                item=items[index],
                health=health_facts[index],
            )
            player.revealed_stats = []

        room.status = "in_game"
        return room

    def reveal_stat(self, room_code: str, player_id: str, stat_name: str) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Room not found")
        if room.status != "in_game":
            raise ValueError("Game is not started")
        if stat_name not in {"profession", "phobia", "item", "health"}:
            raise ValueError("Unknown stat")

        player = next((value for value in room.players if value.id == player_id), None)
        if player is None:
            raise ValueError("Player not found")
        if player.stats is None:
            raise ValueError("Player has no stats")

        typed_stat_name = cast(StatName, stat_name)
        if typed_stat_name not in player.revealed_stats:
            player.revealed_stats.append(typed_stat_name)
        return room

    def submit_vote(self, room_code: str, voter_id: str, target_id: str, vote: str) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Room not found")
        if room.status != "in_game":
            raise ValueError("Game is not started")
        if vote not in {"for", "against"}:
            raise ValueError("Invalid vote")

        voter = next((p for p in room.players if p.id == voter_id), None)
        target = next((p for p in room.players if p.id == target_id), None)
        if voter is None or target is None:
            raise ValueError("Player not found")
        if voter.is_kicked or target.is_kicked:
            raise ValueError("Cannot vote for or as a kicked player")
        if voter_id == target_id:
            raise ValueError("Cannot vote for yourself")

        if getattr(room, 'votes', None) is None:
            room.votes = {}

        if voter_id not in room.votes:
            room.votes[voter_id] = {}

        room.votes[voter_id][target_id] = vote
        self._check_voting_completion(room)
        return room

    def _check_voting_completion(self, room: GameRoom) -> None:
        active_players = [p for p in room.players if not p.is_kicked]
        n_active = len(active_players)
        if n_active <= 1:
            return

        expected_total_votes = n_active * (n_active - 1)
        
        total_votes = 0
        against_counts = {p.id: 0 for p in active_players}

        room_votes = getattr(room, 'votes', {})
        for v_id, targets in room_votes.items():
            for t_id, v_vote in targets.items():
                # Only count active players voting for active opponent players
                if any(p.id == v_id for p in active_players) and t_id in against_counts and v_id != t_id:
                    total_votes += 1
                    if v_vote == "against":
                        against_counts[t_id] += 1

        if total_votes >= expected_total_votes:
            max_against = -1
            kicked_id = None
            for p_id, count in against_counts.items():
                if count > max_against:
                    max_against = count
                    kicked_id = p_id

            if kicked_id is not None:
                for player in room.players:
                    if player.id == kicked_id:
                        player.is_kicked = True
                        player.revealed_stats = ["profession", "phobia", "item", "health"]
            # reset votes for the next round
            room.votes = {}

    def build_room_view_for_player(self, room_code: str, viewer_id: str) -> dict:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Room not found")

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

