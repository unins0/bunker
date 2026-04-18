import json
import random
import string
import uuid
from pathlib import Path
from typing import Dict, Literal, cast

from .i18n import DEFAULT_LANG, NotFoundError, get_messages
from .models import (
    ActiveVote,
    GameRoom,
    PlayerStats,
    PresenceStatus,
    PublicPlayer,
    RoomStatus,
)
from .stat_keys import DATA_FILES, STAT_KEY_SET, STAT_KEYS, StatName

ROOM_CODE_LENGTH = 5
ROOM_CODE_ALPHABET = string.ascii_uppercase + string.digits


class RoomManager:
    def __init__(self, default_lang: str = DEFAULT_LANG) -> None:
        self.rooms: Dict[str, GameRoom] = {}
        self._data_dir = Path(__file__).resolve().parent.parent / "data"
        self._pools: dict[str, list[str]] = {}
        self._default_lang = default_lang
        for key in STAT_KEYS:
            path = self._data_dir / DATA_FILES[key]
            self._pools[key] = self._load_data(path)

    def get_stat_file_path(self, key: str, lang: str = DEFAULT_LANG) -> str:
        from .stat_keys import validate_stat_key

        if not validate_stat_key(key):
            msg = get_messages(lang)
            raise ValueError(msg.unknown_stat_key)
        return str(self._data_dir / DATA_FILES[key])

    def create_room(self, lang: str | None = None) -> GameRoom:
        room_code = self._generate_unique_room_code()
        lang = lang if lang in ("en", "ru") else self._default_lang
        room = GameRoom(room_code=room_code, lang=lang)
        self.rooms[room_code] = room
        return room

    def get_room(self, room_code: str) -> GameRoom | None:
        return self.rooms.get(room_code.upper())

    def is_room_full(self, room_code: str) -> bool:
        room = self.get_room(room_code)
        if room is None:
            return False
        return len(room.players) >= 10

    def get_player_count(self, room_code: str) -> int:
        room = self.get_room(room_code)
        if room is None:
            return 0
        return len(room.players)

    def reset_room(self, room_code: str) -> GameRoom | None:
        room = self.get_room(room_code)
        if room is None:
            return None
        room.status = RoomStatus.LOBBY
        for player in room.players:
            player.stats = None
            player.revealed_stats = []
            player.is_observer = False
        room.active_vote = None
        return room

    def delete_room(self, room_code: str) -> None:
        self.rooms.pop(room_code.upper(), None)

    def join_or_resume(
        self, room_code: str, name: str, resume_id: str | None, lang: str | None = None
    ) -> tuple[GameRoom, PublicPlayer]:
        room = self.get_room(room_code)
        if room is None:
            msg = get_messages(lang or self._default_lang)
            raise ValueError(msg.room_not_found)

        clean_name = name.strip()
        if not clean_name:
            msg = get_messages(lang or room.lang)
            raise ValueError(msg.player_name_empty)

        short_name = clean_name[:32]

        if resume_id and resume_id.strip():
            return self.resume_player(room_code, clean_name, resume_id.strip(), lang)

        for player in room.players:
            if player.name != short_name:
                continue
            msg = get_messages(lang or room.lang)
            if player.presence == PresenceStatus.ONLINE:
                raise ValueError(msg.nickname_taken_online)
            if player.presence in (PresenceStatus.DISCONNECTED, PresenceStatus.LEFT):
                player.presence = PresenceStatus.ONLINE
                return room, player
            if player.presence == PresenceStatus.KICKED:
                raise ValueError(msg.nickname_blocked)

        return self.add_player(room_code, clean_name, lang)

    def add_player(
        self, room_code: str, name: str, lang: str | None = None
    ) -> tuple[GameRoom, PublicPlayer]:
        room = self.get_room(room_code)
        if room is None:
            msg = get_messages(lang or self._default_lang)
            raise ValueError(msg.room_not_found)

        clean_name = name.strip()
        if not clean_name:
            msg = get_messages(lang or room.lang)
            raise ValueError(msg.player_name_empty)

        short_name = clean_name[:32]
        msg = get_messages(lang or room.lang)
        if any(
            p.name == short_name and p.presence == PresenceStatus.ONLINE
            for p in room.players
        ):
            raise ValueError(msg.nickname_taken_online)

        player = PublicPlayer(
            id=uuid.uuid4().hex[:8],
            name=short_name,
            is_host=len(room.players) == 0,
            presence=PresenceStatus.ONLINE,
        )
        room.players.append(player)
        return room, player

    def resume_player(
        self, room_code: str, name: str, player_id: str, lang: str | None = None
    ) -> tuple[GameRoom, PublicPlayer]:
        room = self.get_room(room_code)
        if room is None:
            msg = get_messages(lang or self._default_lang)
            raise ValueError(msg.room_not_found)

        clean_name = name.strip()
        if not clean_name:
            msg = get_messages(lang or room.lang)
            raise ValueError(msg.player_name_empty)

        pid = player_id.strip()
        msg = get_messages(lang or room.lang)
        for player in room.players:
            if player.id == pid and player.name == clean_name[:32]:
                if player.presence == PresenceStatus.KICKED:
                    raise ValueError(msg.nickname_blocked)
                player.presence = PresenceStatus.ONLINE
                return room, player

        raise ValueError(msg.session_not_found)

    def mark_disconnected(self, room_code: str, player_id: str) -> GameRoom | None:
        room = self.get_room(room_code)
        if room is None:
            return None
        player = next((p for p in room.players if p.id == player_id), None)
        if player is None:
            return room
        if player.presence in (PresenceStatus.KICKED, PresenceStatus.LEFT):
            return room
        if player.presence == PresenceStatus.ONLINE:
            player.presence = PresenceStatus.DISCONNECTED
        return room

    def mark_left(self, room_code: str, player_id: str) -> GameRoom | None:
        room = self.get_room(room_code)
        if room is None:
            return None
        player = next((p for p in room.players if p.id == player_id), None)
        if player is None:
            return room
        player.presence = PresenceStatus.LEFT
        if player.is_host and room.players:
            player.is_host = False
            self._assign_host(room, exclude_id=player_id)
        return room

    def remove_player(self, room_code: str, player_id: str) -> GameRoom | None:
        room = self.get_room(room_code)
        if room is None:
            return None
        for i, player in enumerate(room.players):
            if player.id == player_id:
                room.players.pop(i)
                if player.is_host and room.players:
                    self._assign_host(room)
                return room
        return room

    def kick_player(
        self,
        room_code: str,
        requester_id: str,
        target_id: str,
        lang: str | None = None,
    ) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            msg = get_messages(lang or self._default_lang)
            raise ValueError(msg.room_not_found)
        msg = get_messages(lang or room.lang)
        host = next((p for p in room.players if p.is_host), None)
        if host is None or host.id != requester_id:
            raise ValueError(msg.only_host_can_action)
        if target_id == requester_id:
            raise ValueError(msg.cannot_kick_self)
        target = next((p for p in room.players if p.id == target_id), None)
        if target is None:
            raise ValueError(msg.player_not_found)
        target.presence = PresenceStatus.KICKED
        if room.active_vote:
            room.active_vote = None
        return room

    def start_vote(self, room_code: str, requester_id: str, lang: str | None = None) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            msg = get_messages(lang or self._default_lang)
            raise ValueError(msg.room_not_found)
        msg = get_messages(lang or room.lang)
        if room.status != RoomStatus.IN_GAME:
            raise ValueError(msg.vote_not_available)
        host = next((p for p in room.players if p.is_host), None)
        if host is None or host.id != requester_id:
            raise ValueError(msg.only_host_can_action)
        if room.active_vote is not None:
            raise ValueError(msg.vote_not_available)
        candidates = [
            p.id
            for p in room.players
            if not p.is_observer and p.presence != PresenceStatus.KICKED
        ]
        if len(candidates) < 2:
            raise ValueError(msg.min_2_players_needed)

        target_id = candidates[0]
        eligible = [
            p.id
            for p in room.players
            if p.id != target_id
            and p.presence == PresenceStatus.ONLINE
            and not p.is_observer
        ]
        if len(eligible) == 0:
            raise ValueError(msg.no_voting_players)

        room.active_vote = ActiveVote(
            candidates=candidates,
            current_index=0,
            results={c: 0 for c in candidates},
            eligible_voter_ids=eligible,
            votes={},
        )
        return room

    def cast_vote(
        self,
        room_code: str,
        voter_id: str,
        choice: str,
        lang: str | None = None,
    ) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            msg = get_messages(lang or self._default_lang)
            raise ValueError(msg.room_not_found)
        msg = get_messages(lang or room.lang)
        vote = room.active_vote
        if vote is None:
            raise ValueError(msg.vote_not_available)
        if voter_id not in vote.eligible_voter_ids:
            raise ValueError(msg.not_eligible_voter)
        target_id = vote.candidates[vote.current_index]
        if voter_id == target_id:
            raise ValueError(msg.cannot_vote_for_target)
        if choice not in ("yes", "no"):
            raise ValueError(msg.invalid_vote_choice)
        vote.votes[voter_id] = cast(Literal["yes", "no"], choice)
        if len(vote.votes) >= len(vote.eligible_voter_ids):
            self._advance_vote(room)
        return room

    def _advance_vote(self, room: GameRoom) -> None:
        vote = room.active_vote
        if vote is None:
            return
        target_id = vote.candidates[vote.current_index]
        yes_count = sum(1 for v in vote.votes.values() if v == "yes")
        vote.results[target_id] += yes_count
        vote.current_index += 1
        if vote.current_index >= len(vote.candidates):
            self._finish_voting_session(room)
            return

        next_target = vote.candidates[vote.current_index]
        eligible = [
            p.id
            for p in room.players
            if p.id != next_target
            and p.presence == PresenceStatus.ONLINE
            and not p.is_observer
        ]
        if not eligible:
            self._advance_vote(room)
            return

        vote.eligible_voter_ids = eligible
        vote.votes = {}

    def _finish_voting_session(self, room: GameRoom) -> None:
        vote = room.active_vote
        if vote is None:
            return
        results = vote.results
        if not results:
            room.active_vote = None
            return

        max_votes = max(results.values())
        losers = [c for c, v in results.items() if v == max_votes]

        if max_votes > 0 and len(losers) > 0:
            target_id = losers[0]
            target = next((p for p in room.players if p.id == target_id), None)
            if target is not None:
                for key in STAT_KEYS:
                    typed = cast(StatName, key)
                    if typed not in target.revealed_stats:
                        target.revealed_stats.append(typed)
                target.is_observer = True
                target.presence = PresenceStatus.KICKED

        room.active_vote = None

    def start_game(self, room_code: str, requester_id: str, lang: str | None = None) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            msg = get_messages(lang or self._default_lang)
            raise ValueError(msg.room_not_found)
        msg = get_messages(lang or room.lang)
        if room.status != RoomStatus.LOBBY:
            raise ValueError(msg.game_already_started)

        online_players = [
            p
            for p in room.players
            if p.presence == PresenceStatus.ONLINE and not p.is_observer
        ]
        if len(online_players) < 2:
            raise ValueError(msg.min_2_players_needed)

        host = next((player for player in room.players if player.is_host), None)
        if host is None or host.id != requester_id:
            raise ValueError(msg.only_host_can_action)
        if host.presence != PresenceStatus.ONLINE or host.is_observer:
            raise ValueError(msg.host_must_be_online)

        for p in room.players:
            p.is_observer = False

        count = len(room.players)
        for key in STAT_KEYS:
            if count > len(self._pools[key]):
                raise ValueError(msg.deck_too_small)

        samples = {key: random.sample(self._pools[key], count) for key in STAT_KEYS}

        for index, player in enumerate(room.players):
            stats_dict = {key: samples[key][index] for key in STAT_KEYS}
            player.stats = PlayerStats(**stats_dict)
            player.revealed_stats = []

        room.status = RoomStatus.IN_GAME
        room.active_vote = None
        return room

    def reveal_stat(
        self, room_code: str, player_id: str, stat_name: str, lang: str | None = None
    ) -> GameRoom:
        room = self.get_room(room_code)
        if room is None:
            msg = get_messages(lang or self._default_lang)
            raise ValueError(msg.room_not_found)
        msg = get_messages(lang or room.lang)
        if stat_name not in STAT_KEY_SET:
            raise ValueError(msg.unknown_stat)
        player = next((p for p in room.players if p.id == player_id), None)
        if player is None:
            raise ValueError(msg.player_not_found)
        if stat_name not in player.revealed_stats:
            player.revealed_stats.append(cast(StatName, stat_name))
        return room

    def build_room_view_for_player(self, room_code: str, viewer_id: str) -> dict:
        room = self.get_room(room_code)
        if room is None:
            raise ValueError("Room not found")

        payload = room.model_dump(mode="json")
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

        if payload.get("active_vote") and "votes" in payload["active_vote"]:
            del payload["active_vote"]["votes"]

        return payload

    def _assign_host(self, room: GameRoom, exclude_id: str | None = None) -> None:
        for player in room.players:
            if player.id != exclude_id and player.presence == PresenceStatus.ONLINE:
                player.is_host = True
                for other in room.players:
                    if other.id != player.id:
                        other.is_host = False
                return
        # fallback: assign to first non-excluded player
        for player in room.players:
            if player.id != exclude_id:
                player.is_host = True
                for other in room.players:
                    if other.id != player.id:
                        other.is_host = False
                return

    @staticmethod
    def _load_data(path: Path) -> list[str]:
        if not path.exists():
            raise FileNotFoundError(f"Data file not found: {path}")
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, list) or len(data) == 0:
            raise ValueError(f"Expected a non-empty JSON array of strings in {path}")
        return [str(item) for item in data]

    def _generate_unique_room_code(self) -> str:
        while True:
            code = "".join(random.choices(ROOM_CODE_ALPHABET, k=ROOM_CODE_LENGTH))
            if code not in self.rooms:
                return code