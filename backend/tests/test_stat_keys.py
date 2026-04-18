# Stat key constants tests

import pytest
from app.stat_keys import (
    STAT_KEYS,
    ALL_STAT_KEYS,
    GAMEPLAY_STAT_KEYS,
    OPTIONAL_STAT_KEYS,
    REQUIRED_STAT_KEYS,
    validate_stat_key,
)


class TestConstants:
    def test_stat_keys_not_empty(self):
        assert len(STAT_KEYS) > 0

    def test_all_stat_keys_equals_stat_keys(self):
        assert ALL_STAT_KEYS == STAT_KEYS

    def test_gameplay_stat_keys_are_subset(self):
        for key in GAMEPLAY_STAT_KEYS:
            assert key in STAT_KEYS

    def test_optional_and_required_are_mutually_exclusive(self):
        shared = set(OPTIONAL_STAT_KEYS) & set(REQUIRED_STAT_KEYS)
        assert len(shared) == 0


class TestValidateStatKey:
    def test_valid_keys(self):
        for key in STAT_KEYS:
            assert validate_stat_key(key) is True

    def test_invalid_keys(self):
        assert validate_stat_key("") is False
        assert validate_stat_key("invalid") is False
        assert validate_stat_key("sex_age_extra") is False