import json
from pathlib import Path
from typing import Any

import pytest

BACKEND_ROOT = Path(__file__).parent.parent
DATA_DIR = BACKEND_ROOT / "data"


def load_json(filename: str) -> Any:
    path = DATA_DIR / filename
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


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
def room_manager():
    from app.room_manager import RoomManager
    return RoomManager()


@pytest.fixture
def player_stats_valid() -> dict:
    return {
        "sex_age": "М, 25",
        "gender": "Мужской",
        "body_type": "Среднее",
        "profession": "Инженер",
        "health": "Здоров",
        "hobby": "Шахматы",
        "phobia": "Нет",
        "large_inventory": "Велосипед",
        "backpack": "Ноутбук",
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