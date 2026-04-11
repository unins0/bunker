from __future__ import annotations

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

STAT_KEY_SET = frozenset(STAT_KEYS)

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
