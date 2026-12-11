## Copyright (C) 2026 by Higher Expectations for Racine County
"""Shared fixtures for the hercpycsv tests."""

import pytest

from hercpycsv import build_standard_rules, Dialect, ScoringRule
from hercpycsv.column import parse_date


@pytest.fixture(autouse=True)
def fresh_date_cache():
    r"""Start and end every test with an empty date cache."""
    parse_date.cache_clear()
    yield
    parse_date.cache_clear()


@pytest.fixture(scope="function")
def standard_dialect() -> Dialect:
    return Dialect()


@pytest.fixture(scope="function")
def standard_rules(standard_dialect) -> list[ScoringRule]:
    return build_standard_rules(standard_dialect)
