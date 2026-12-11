
import pytest

from hercpycsv import build_standard_rules, Dialect, ScoringRule


@pytest.fixture(scope="function")
def standard_dialect() -> Dialect:
    return Dialect()


@pytest.fixture(scope="function")
def standard_rules(standard_dialect) -> list[ScoringRule]:
    return build_standard_rules(standard_dialect)
