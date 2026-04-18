"""Internationalization for bunker backend."""

from dataclasses import dataclass


class NotFoundError(ValueError):
    """Raised when a requested entity (room, player) does not exist."""
    pass


@dataclass(frozen=True)
class Messages:
    """All translatable error messages for one locale."""

    # Room errors
    room_not_found: str
    player_name_empty: str
    nickname_taken_online: str
    nickname_blocked: str
    session_not_found: str
    session_resume_failed: str

    # Permission errors
    only_host_can_action: str
    cannot_kick_self: str
    player_not_found: str

    # Game state errors
    vote_not_available: str
    not_eligible_voter: str
    cannot_vote_for_target: str
    invalid_vote_choice: str
    no_voting_players: str
    game_already_started: str
    min_2_players_needed: str
    host_must_be_online: str
    deck_too_small: str

    # Stat errors
    unknown_stat: str
    unknown_stat_key: str
    data_file_missing: str
    data_file_invalid: str

    # Room full
    room_full: str

    # Internal errors
    room_manager_not_initialized: str


EN = Messages(
    room_not_found="Room not found",
    player_name_empty="Player name cannot be empty",
    nickname_taken_online="This nickname is already taken by a player online",
    nickname_blocked="Entry is blocked for this nickname",
    session_not_found="Session not found. Check your nickname or join as a new player.",
    session_resume_failed="Session resume failed",

    only_host_can_action="Only the host can perform this action",
    cannot_kick_self="Cannot kick yourself",
    player_not_found="Player not found",

    vote_not_available="Voting is only available during the game",
    not_eligible_voter="You are not participating in this vote",
    cannot_vote_for_target="The vote target cannot vote",
    invalid_vote_choice="Invalid vote choice",
    no_voting_players="No players eligible to vote",
    game_already_started="The game has already started",
    min_2_players_needed="At least 2 players must be online to start",
    host_must_be_online="The host must be online",
    deck_too_small="Not enough cards in the deck",

    unknown_stat="Unknown stat",
    unknown_stat_key="Unknown stat key",
    data_file_missing="Data file not found",
    data_file_invalid="Expected a non-empty JSON array of strings in",

    room_full="Room is full",

    room_manager_not_initialized="Room manager not initialized",
)

RU = Messages(
    room_not_found="Комната не найдена",
    player_name_empty="Имя игрока не может быть пустым",
    nickname_taken_online="Этот ник уже занят игроком в сети",
    nickname_blocked="Вход в комнату для этого ника закрыт",
    session_not_found="Сессия не найдена. Проверьте ник или войдите как новый игрок.",
    session_resume_failed="Не удалось возобновить сессию",

    only_host_can_action="Только хост может выполнить это действие",
    cannot_kick_self="Нельзя исключить себя",
    player_not_found="Игрок не найден",

    vote_not_available="Голосование доступно только во время игры",
    not_eligible_voter="Вы не участвуете в этом голосовании",
    cannot_vote_for_target="Цель голосования не голосует",
    invalid_vote_choice="Некорректный голос",
    no_voting_players="Нет игроков, которые могут голосовать",
    game_already_started="Игра уже начата",
    min_2_players_needed="Нужно минимум 2 игрока в сети",
    host_must_be_online="Хост должен быть в сети",
    deck_too_small="Недостаточно карточек в колоде",

    unknown_stat="Неизвестная характеристика",
    unknown_stat_key="Неизвестный ключ характеристики",
    data_file_missing="Файл данных не найден",
    data_file_invalid="Ожидался непустой JSON-массив строк в",

    room_full="Комната заполнена",

    room_manager_not_initialized="Room manager not initialized",
)

SUPPORTED = {"en": EN, "ru": RU}
DEFAULT_LANG = "ru"


def get_messages(lang: str) -> Messages:
    """Return Messages for the given language code, falling back to English."""
    return SUPPORTED.get(lang, EN)