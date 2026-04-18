import json
import os
from pathlib import Path
from typing import Literal

STAT_KEYS: tuple[str, ...] = (
    "sex_age",
    "gender",
    "body_type",
    "profession",
    "health",
    "hobby",
    "phobia",
    "large_inventory",
    "backpack",
    "extra_info",
)

StatName = Literal[
    "sex_age",
    "gender",
    "body_type",
    "profession",
    "health",
    "hobby",
    "phobia",
    "large_inventory",
    "backpack",
    "extra_info",
]

DATA_FILES: dict[str, str] = {
    "sex_age": "sex_age.json",
    "gender": "gender.json",
    "body_type": "body_type.json",
    "profession": "professions.json",
    "health": "health.json",
    "hobby": "hobbies.json",
    "phobia": "phobias.json",
    "large_inventory": "large_inventory.json",
    "backpack": "backpack.json",
    "extra_info": "extra_info.json",
}

# Optional stats are revealed voluntarily, not part of core pool
OPTIONAL_STAT_KEYS: tuple[str, ...] = (
    "large_inventory",
    "backpack",
    "extra_info",
)

# Core stats that form the gameplay pool
REQUIRED_STAT_KEYS: tuple[str, ...] = tuple(
    k for k in STAT_KEYS if k not in OPTIONAL_STAT_KEYS
)

ALL_STAT_KEYS = STAT_KEYS
GAMEPLAY_STAT_KEYS = REQUIRED_STAT_KEYS
STAT_KEY_SET = set(STAT_KEYS)


def get_data_dir() -> Path:
    # data/ is at the repo root, one level above this package
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    if not data_dir.exists():
        raise FileNotFoundError(f"data directory not found at {data_dir}")
    return data_dir


def get_stat_file(key: str, lang: str = "en") -> str:
    """Return filesystem path for a stat file given its key."""
    if key not in STAT_KEY_SET:
        from .i18n import get_messages
        msg = get_messages(lang)
        raise ValueError(msg.unknown_stat_key)
    filename = DATA_FILES[key]
    return str(get_data_dir() / filename)


def get_all_stat_files() -> list[str]:
    """Return list of filesystem paths for all stat files."""
    data_dir = get_data_dir()
    return [str(data_dir / DATA_FILES[key]) for key in STAT_KEYS]


def validate_stat_key(key: str) -> bool:
    """Return True if the given key is a known stat key."""
    return key in STAT_KEY_SET