# Data file integrity tests

import json
import pytest
from pathlib import Path

BACKEND_ROOT = Path(__file__).parent.parent
DATA_DIR = BACKEND_ROOT / "data"

EXPECTED_FILES = [
    "sex_age.json",
    "gender.json",
    "body_type.json",
    "professions.json",
    "health.json",
    "hobbies.json",
    "phobias.json",
    "large_inventory.json",
    "backpack.json",
    "extra_info.json",
]


class TestDataFiles:
    def test_files_exist(self):
        for fname in EXPECTED_FILES:
            assert (DATA_DIR / fname).exists(), f"{fname} missing"

    def test_files_parseable(self):
        for fname in EXPECTED_FILES:
            path = DATA_DIR / fname
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            assert isinstance(data, list), f"{fname} must be a JSON list"
            assert len(data) > 0, f"{fname} must not be empty"