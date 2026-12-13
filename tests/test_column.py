## Copyright (C) 2026 by Higher Expectations for Racine County

from datetime import date
from typing import Any
from re import escape

import pytest

from hercpycsv import (
    Column,
    BoolColumn,
    DateColumn,
    EnumColumn,
    FloatColumn,
    IntColumn,
    TextColumn,
)
from hercpycsv.column import(
    parse_date,
    DATE_CACHE_SIZE,
)
from hercpycsv.defaults import TRUTHY, FALSEY

ALLOWED: tuple[str, ...] = ("foo", "bar")
BOOLEANS: dict[str, set[str]] = {"truthies": {"t", "y"}, "falsies": {"f", "n"}}


@pytest.fixture(scope="function")
def build_column():
    def func(val_class: type[Column[Any]], setup: Any) -> Column[Any]:
        if isinstance(setup, tuple):
            return val_class(*setup)
        if isinstance(setup, dict):
            return val_class(**setup)
        return val_class()

    return func


@pytest.mark.parametrize(
    "setup,text,should_be",
    [
        ((TRUTHY, FALSEY), "on", 1.0),
        ((TRUTHY, FALSEY), "off", 1.0),
        (BOOLEANS, "1", 0.0),
        (BOOLEANS, "y", 1.0),
        ((TRUTHY, FALSEY), "", 0.0),
        ((TRUTHY, FALSEY), None, 0.0),
    ],
)
def test_validate_bool(build_column, setup, text, should_be):
    column = build_column(BoolColumn, setup)
    assert column.validate(text) == should_be


@pytest.mark.parametrize(
    "setup,text,should_be",
    [
        (None, "10-01-1977", 0.0),
        (None, "1977-10-02", 1.0),
        ((r"%m-%d-%Y",), "10-03-1977", 1.0),
        ((r"%m-%d-%Y",), "1977-10-04", 0.0),
        ((r"%Y-%m-%d", r"%m-%d-%Y"), "10-05-1977", 1.0),
        ((r"%Y-%m-%d", r"%m-%d-%Y"), "1977-10-06", 1.0),
        (None, "", 0.0),
        (None, None, 0.0),
    ],
)
def test_validate_date(build_column, setup, text, should_be):
    column = build_column(DateColumn, setup)
    assert column.validate(text) == should_be


@pytest.mark.parametrize("text,should_be", [("foo", 1.0), ("baz", 0.0)])
def test_validate_enum(text, should_be):
    column = EnumColumn(*ALLOWED)
    assert column.validate(text) == should_be


@pytest.mark.parametrize(
    "setup,text,should_be",
    [
        (None, "3.14", 1.0),
        (None, "3,14", 0.0),
        (None, "", 0.0),
        (None, None, 0.0),
        (",", "3.14", 0.0),
        (",", "3,14", 1.0),
        (".", "3.14", 1.0),
        (".", "3,14", 0.0),
    ],
)
def test_validate_float(setup, text, should_be):
    column = FloatColumn(setup)
    assert column.validate(text) == should_be


@pytest.mark.parametrize(
    "text,should_be",
    [
        ("-42", 1.0),
        ("420", 1.0),
        ("-42.0", 0.0),
        ("forty-two", 0.0),
        ("", 0.0),
        (None, 0.0),
    ],
)
def test_validate_integer(text, should_be):
    column = IntColumn()
    assert column.validate(text) == should_be


@pytest.mark.parametrize(
    "text,should_be",
    [
        ("forty-two", 1.0),
        (r'"forty-two', 1.0),
        (r"'forty-two", 1.0),
    ],
)
def test_validate_text(text: str, should_be: float):
    r"""Any non-raising version of text validation"""
    column = TextColumn()
    assert column.validate(text) == should_be


@pytest.mark.parametrize(
    "val_class,setup,text,should_be",
    [
        (BoolColumn, (TRUTHY, FALSEY), "on", True),
        (BoolColumn, (TRUTHY, FALSEY), "off", False),
        (BoolColumn, BOOLEANS, "y", True),
        (BoolColumn, BOOLEANS, "n", False),
        (DateColumn, None, "1977-10-02", date(1977, 10, 2)),
        (DateColumn, None, None, None),
        (DateColumn, (r"%m-%d-%Y",), "10-03-1977", date(1977, 10, 3)),
        (
            DateColumn,
            (r"%m-%d-%Y", r"%Y-%m-%d"),
            "10-05-1977",
            date(1977, 10, 5),
        ),
        (
            DateColumn,
            (r"%m-%d-%Y", r"%Y-%m-%d"),
            "1977-10-06",
            date(1977, 10, 6),
        ),
        (EnumColumn, ALLOWED, "foo", "foo"),
        (FloatColumn, None, "3.14", 3.14),
        (FloatColumn, (",",), "-6,28", -6.28),
        (FloatColumn, (".",), "-9.42", -9.42),
        (IntColumn, None, "-42", -42),
        (IntColumn, None, "420", 420),
        (TextColumn, None, "forty-two", "forty-two"),
        (TextColumn, None, r'"forty-two', '"forty-two'),
    ],
)
def test_coercion(
    build_column,
    val_class: type[Column],
    setup: dict[str, Any] | None,
    text: str,
    should_be: Any,
):
    r"""Any non-raising version of text validation"""
    column = build_column(val_class, setup)
    assert column.coerce(text) == should_be


def test_date_validator_with_just_args():
    "my snazzy paramerization can't handle this particular argument format"
    column = DateColumn(r"%m-%d-%Y")
    assert column.validate("10-03-2021") == 1.0
    assert column.validate("2022-10-04") == 0.0


def test_enum_validator_with_bad_coercion():
    "my snazzy paramerization can't handle this particular result"
    column = EnumColumn(*ALLOWED)
    msg = "'Hork' not in ['bar', 'foo']"
    with pytest.raises(ValueError, match=escape(msg)):
        column.coerce("Hork")


# One configured column of each type, with a value it accepts.
EVERY_COLUMN: list[tuple[Column[Any], type, str]] = [
    (BoolColumn(TRUTHY, FALSEY), bool, "yes"),
    (DateColumn(), date, "1977-10-02"),
    (EnumColumn(*ALLOWED), str, "foo"),
    (FloatColumn(), float, "3.14"),
    (IntColumn(), int, "42"),
    (TextColumn(), str, "forty-two"),
]
EVERY_COLUMN_IDS = ["bool", "date", "enum", "float", "int", "text"]


def test_base_datatype_must_be_overridden():
    with pytest.raises(NotImplementedError, match="define this column's type"):
        Column.datatype()


@pytest.mark.parametrize(
    ("column", "datatype", "_"), EVERY_COLUMN, ids=EVERY_COLUMN_IDS
)
def test_datatype(column, datatype, _):
    assert column.datatype() is datatype


@pytest.mark.parametrize(
    ("column", "datatype", "text"), EVERY_COLUMN, ids=EVERY_COLUMN_IDS
)
def test_coerce_returns_the_declared_datatype(column, datatype, text):
    assert isinstance(column.coerce(text), datatype)


@pytest.mark.parametrize(("column", "_", "text"), EVERY_COLUMN, ids=EVERY_COLUMN_IDS)
def test_outer_whitespace_is_ignored(column, _, text):
    assert column.validate(f"  {text}\t") == 1.0
    assert column.coerce(f"  {text}\t") == column.coerce(text)


@pytest.mark.parametrize(("column", "_", "__"), EVERY_COLUMN, ids=EVERY_COLUMN_IDS)
@pytest.mark.parametrize(
    "blank", ["", "   ", "\t", None], ids=["empty", "spaces", "tab", "none"]
)
def test_blank_cells_coerce_to_none(column, _, __, blank):
    assert column.coerce(blank) is None


@pytest.mark.parametrize("text", ["YES", "Off", " TRUE "])
def test_bool_ignores_case(text):
    assert BoolColumn(TRUTHY, FALSEY).validate(text) == 1.0


def test_text_column_defaults():
    column = TextColumn()
    assert column.is_free_text is False
    assert column.max_expected_len == -1


def test_text_column_settings():
    column = TextColumn(is_free=True, max_len=50)
    assert column.is_free_text is True
    assert column.max_expected_len == 50

# ---------------------------------------------------------------------------
# The shared date cache
# ---------------------------------------------------------------------------


def cache_info():
    r"""The date cache's statistics; pylint misreads ``lru_cache`` attributes."""
    return parse_date.cache_info()  # pylint: disable=no-value-for-parameter


def test_each_test_starts_with_an_empty_date_cache():
    assert cache_info().currsize == 0


def test_date_cache_has_the_configured_size():
    assert cache_info().maxsize == DATE_CACHE_SIZE


def test_repeated_dates_are_parsed_once():
    column = DateColumn()

    first = column.coerce("1977-10-02")
    second = column.coerce("1977-10-02")

    assert first == date(1977, 10, 2)
    assert second is first
    assert cache_info()[:2] == (1, 1)  # hits, misses


def test_failed_parses_are_cached():
    column = DateColumn()

    assert column.validate("not a date") == 0.0
    assert column.validate("not a date") == 0.0
    assert cache_info()[:2] == (1, 1)


def test_cached_failures_still_raise_on_coerce():
    column = DateColumn()
    msg = escape("'not a date'") + ".*did not match any expected format"

    for _ in range(2):
        with pytest.raises(ValueError, match=msg):
            column.coerce("not a date")


def test_blank_cells_are_coerced_without_the_date_cache():
    assert DateColumn().coerce("   ") is None
    assert cache_info().currsize == 0


def test_columns_with_different_formats_keep_separate_entries():
    month_first = DateColumn(r"%m/%d/%Y")
    day_first = DateColumn(r"%d/%m/%Y")

    assert month_first.coerce("01/02/2003") == date(2003, 1, 2)
    assert day_first.coerce("01/02/2003") == date(2003, 2, 1)
    assert cache_info()[:2] == (0, 2)


def test_columns_with_the_same_formats_share_entries():
    DateColumn().coerce("1977-10-02")
    DateColumn(r"%Y-%m-%d").coerce("1977-10-02")

    assert cache_info()[:2] == (1, 1)


@pytest.mark.parametrize(
    ("formats", "expected"),
    [
        ((r"%m/%d/%Y", r"%d/%m/%Y"), date(2003, 1, 2)),
        ((r"%d/%m/%Y", r"%m/%d/%Y"), date(2003, 2, 1)),
    ],
)
def test_first_matching_format_wins_and_stays_cached(formats, expected):
    column = DateColumn(*formats)

    assert column.coerce("01/02/2003") == expected
    assert column.coerce("01/02/2003") == expected
