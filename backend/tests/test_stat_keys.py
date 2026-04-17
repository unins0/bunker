"""Tests for bunker/backend/app/stat_keys.py"""

import pytest
from app.stat_keys import (
    STAT_KEYS,
    ALL_STAT_KEYS,
    GAMEPLAY_STAT_KEYS,
    OPTIONAL_STAT_KEYS,
    REQUIRED_STAT_KEYS,
    get_stat_file,
    get_all_stat_files,
    validate_stat_key,
)


class TestConstants:
    def test_stat_keys_is_sorted_list(self):
        assert isinstance(STAT_KEYS, list)
        assert len(STAT_KEYS) > 0
        assert STAT_KEYS == sorted(STAT_KEYS)

    def test_all_stat_keys_equals_stat_keys(self):
        assert ALL_STAT_KEYS == STAT_KEYS

    def test_gameplay_stat_keys_count(self):
        assert len(GAMEPLAY_STAT_KEYS) == len(STAT_KEYS) - len(OPTIONAL_STAT_KEYS)

    def test_gameplay_stat_keys_are_subset_of_stat_keys(self):
        for key in GAMEPLAY_STAT_KEYS:
            assert key in STAT_KEYS

    def test_optional_stat_keys_are_subset_of_stat_keys(self):
        for key in OPTIONAL_STAT_KEYS:
            assert key in STAT_KEYS

    def test_required_stat_keys_are_subset_of_stat_keys(self):
        for key in REQUIRED_STAT_KEYS:
            assert key in STAT_KEYS

    def test_optional_and_required_are_mutually_exclusive(self):
        shared = set(OPTIONAL_STAT_KEYS) & set(REQUIRED_STAT_KEYS)
        assert len(shared) == 0

    def test_optional_and_required_together_equal_all(self):
        combined = set(OPTIONAL_STAT_KEYS) | set(REQUIRED_STAT_KEYS)
        assert combined == set(STAT_KEYS)


class TestGetStatFile:
    def test_returns_string_for_valid_key(self):
        for key in STAT_KEYS:
            path = get_stat_file(key)
            assert isinstance(path, str)
            assert ".json" in path

    def test_raises_for_unknown_key(self):
        with pytest.raises(ValueError, match="unknown stat key"):
            get_stat_file("invalid_key")

    def test_path_contains_key_name(self):
        for key in STAT_KEYS:
            path = get_stat_file(key)
            key_basename = key.replace("_", "")
            # Path should end with <key>.json
            assert path.endswith(f"{key}.json")


class TestGetAllStatFiles:
    def test_returns_list(self):
        files = get_all_stat_files()
        assert isinstance(files, list)

    def test_count_matches_stat_keys(self):
        files = get_all_stat_files()
        assert len(files) == len(STAT_KEYS)

    def test_all_entries_are_strings(self):
        files = get_all_stat_files()
        assert all(isinstance(f, str) for f in files)

    def test_all_end_with_json(self):
        files = get_all_stat_files()
        assert all(f.endswith(".json") for f in files)


class TestValidateStatKey:
    def test_returns_true_for_valid_keys(self):
        for key in STAT_KEYS:
            assert validate_stat_key(key) is True

    def test_returns_false_for_invalid_keys(self):
        assert validate_stat_key("") is False
        assert validate_stat_key("invalid") is False
        assert validate_stat_key("sex_age_extra") is False
        assert validate_stat_key("_sex_age") is False

    def test_is_case_sensitive(self):
        assert validate_stat_key("sex_age") is True
        assert validate_stat_key("Sex_Age") is False
        assert validate_stat_key("SEX_AGE") is False