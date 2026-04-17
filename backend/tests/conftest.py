import json
import os
from pathlib import Path
from typing import Dict, Any

import pytest

# Dynamically compute backend path relative to this file
BACKEND_ROOT = Path(__file__).parent.parent
DATA_DIR = BACKEND_ROOT / "data"


def load_json(filename: str) -> Any:
    path = DATA_DIR / filename
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Fixtures – data slices
# ---------------------------------------------------------------------------


@pytest.fixture
def sex_age_data() -> list:
    return load_json("sex_age.json")


@pytest.fixture
def gender_data() -> list:
    return load_json("gender.json")


@pytest.fixture
def body_type_data() -> list:
    return load_json("body_type.json")


@pytest.fixture
def professions_data() -> list:
    return load_json("professions.json")


@pytest.fixture
def health_data() -> list:
    return load_json("health.json")


@pytest.fixture
def hobbies_data() -> list:
    return load_json("hobbies.json")


@pytest.fixture
def phobias_data() -> list:
    return load_json("phobias.json")


@pytest.fixture
def large_inventory_data() -> list:
    return load_json("large_inventory.json")


@pytest.fixture
def backpack_data() -> list:
    return load_json("backpack.json")


@pytest.fixture
def extra_info_data() -> list:
    return load_json("extra_info.json")


@pytest.fixture
def all_data() -> Dict[str, list]:
    return {
        "sex_age": load_json("sex_age.json"),
        "gender": load_json("gender.json"),
        "body_type": load_json("body_type.json"),
        "profession": load_json("professions.json"),
        "health": load_json("health.json"),
        "hobby": load_json("hobbies.json"),
        "phobia": load_json("phobias.json"),
        "large_inventory": load_json("large_inventory.json"),
        "backpack": load_json("backpack.json"),
        "extra_info": load_json("extra_info.json"),
    }


# ---------------------------------------------------------------------------
# Fixtures – app components
# ---------------------------------------------------------------------------


@pytest.fixture
def room_manager():
    """Instantiate RoomManager with a clean state for each test."""
    # Import lazily so conftest can be loaded without hitting import errors
    # in environments where the app has external dependencies.
    from app.room_manager import RoomManager

    return RoomManager()


@pytest.fixture
def player_stats_valid() -> dict:
    return {
        "sex_age": "М, 25",
        "gender": "Мужской",
        "body_type": "Среднее",
        "profession": "Программист",
        "health": "Здоров",
        "hobby": "Музыка",
        "phobia": "Нет",
        "large_inventory": "Велосипед",
        "backpack": "Фонарик",
        "extra_info": "Дополнительная информация",
    }


@pytest.fixture
def player_stats_minimal() -> dict:
    return {
        "sex_age": "Ж, 30",
        "gender": "Женский",
        "body_type": "Полное",
        "profession": "Учитель",
        "health": "Астма",
        "hobby": "Рисование",
        "phobia": "Пауки",
        "large_inventory": "Книга",
        "backpack": "Ноутбук",
        "extra_info": "Минимум",
    }