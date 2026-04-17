"""Tests for data file integrity — bunker/backend/data/"""

import json
import pytest
from pathlib import Path

BACKEND_ROOT = Path(__file__).parent.parent
DATA_DIR = BACKEND_ROOT / "data"

# The 10 expected stat files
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


class TestDataFilesExist:
    def test_all_stat_files_present(self):
        for fname in EXPECTED_FILES:
            assert (DATA_DIR / fname).exists(), f"{fname} missing"

    def test_no_extra_json_files(self, tmp_path=None):
        # All .json files in data/ should be in EXPECTED_FILES
        actual = {f.name for f in DATA_DIR.glob("*.json")}
        expected = set(EXPECTED_FILES)
        extra = actual - expected
        assert len(extra) == 0, f"Unexpected files: {extra}"


class TestDataFilesValidJSON:
    def test_all_files_parseable(self):
        for fname in EXPECTED_FILES:
            path = DATA_DIR / fname
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            assert isinstance(data, list), f"{fname} root must be a list"
            assert len(data) > 0, f"{fname} is empty"


class TestSexAge:
    def test_all_entries_are_strings(self, sex_age_data):
        for entry in sex_age_data:
            assert isinstance(entry, str), f"Non-string entry: {entry!r}"

    def test_format_pattern(self, sex_age_data):
        # Expected format: "М, 25" or "Ж, 30"
        import re
        pattern = re.compile(r"^[МЖ],\s*\d+$")
        for entry in sex_age_data:
            assert pattern.match(entry), f"Unexpected format: {entry!r}"

    def test_both_sexes_present(self, sex_age_data):
        sexes = {e[0] for e in sex_age_data}
        assert "М" in sexes
        assert "Ж" in sexes

    def test_ages_reasonable(self, sex_age_data):
        import re
        ages = [int(re.search(r"\d+", e).group()) for e in sex_age_data]
        for age in ages:
            assert 0 < age < 100, f"Age {age} out of range"


class TestGender:
    def test_all_entries_are_strings(self, gender_data):
        for entry in gender_data:
            assert isinstance(entry, str), f"Non-string entry: {entry!r}"

    def test_minimum_entries(self, gender_data):
        assert len(gender_data) >= 2  # at least male/female variants


class TestBodyType:
    def test_all_entries_are_strings(self, body_type_data):
        for entry in body_type_data:
            assert isinstance(entry, str)

    def test_minimum_count(self, body_type_data):
        assert len(body_type_data) >= 3  # slim, average, full + variants


class TestProfessions:
    def test_all_entries_are_strings(self, professions_data):
        for entry in professions_data:
            assert isinstance(entry, str)

    def test_minimum_count(self, professions_data):
        assert len(professions_data) >= 10, "Need at least 10 professions"

    def test_no_duplicates(self, professions_data):
        assert len(professions_data) == len(set(professions_data))


class TestHealth:
    def test_all_entries_are_strings(self, health_data):
        for entry in health_data:
            assert isinstance(entry, str)

    def test_minimum_count(self, health_data):
        assert len(health_data) >= 5


class TestHobbies:
    def test_all_entries_are_strings(self, hobbies_data):
        for entry in hobbies_data:
            assert isinstance(entry, str)

    def test_minimum_count(self, hobbies_data):
        assert len(hobbies_data) >= 10


class TestPhobias:
    def test_all_entries_are_strings(self, phobias_data):
        for entry in phobias_data:
            assert isinstance(entry, str)

    def test_no_contains_none(self, phobias_data):
        # "Нет" (no phobia) should be in the list
        none_values = [e for e in phobias_data if "нет" in e.lower()]
        assert len(none_values) > 0, "Phobias list should contain 'Нет'"


class TestLargeInventory:
    def test_all_entries_are_strings(self, large_inventory_data):
        for entry in large_inventory_data:
            assert isinstance(entry, str)

    def test_minimum_count(self, large_inventory_data):
        assert len(large_inventory_data) >= 10


class TestBackpack:
    def test_all_entries_are_strings(self, backpack_data):
        for entry in backpack_data:
            assert isinstance(entry, str)

    def test_minimum_count(self, backpack_data):
        assert len(backpack_data) >= 5


class TestExtraInfo:
    def test_all_entries_are_strings(self, extra_info_data):
        for entry in extra_info_data:
            assert isinstance(entry, str)


class TestAllDataFilesConsistentLength:
    def test_all_have_reasonable_minimum(self, all_data):
        MIN = 5
        for key, values in all_data.items():
            assert len(values) >= MIN, f"{key} has only {len(values)} entries (min {MIN})"