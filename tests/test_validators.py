## Copyright (C) 2026 by Higher Expectations for Racine County

from datetime import date
from typing import Any
from re import escape

import pytest

from hercpycsv.validators import (
    Validator,
    ValidateBool,
    ValidateDate,
    ValidateEnum,
    ValidateFloat,
    ValidateInt,
    ValidateText,
)

ALLOWED: list[str] = ["foo", "bar"]
BOOLEANS: dict[str, set[str]] = {"truthies": {"t", "y"}, "falsies": {"f", "n"}}


@pytest.mark.parametrize(
    "val_class,setup,text,should_be",
    [
        (ValidateBool, None, "on", 1.0),
        (ValidateBool, None, "off", 1.0),
        (ValidateBool, BOOLEANS, "1", 0.0),
        (ValidateBool, BOOLEANS, "y", 1.0),
        (ValidateDate, None, "10-01-1977", 0.0),
        (ValidateDate, None, "1977-10-02", 1.0),
        (ValidateDate, {"fmt": r"%m-%d-%Y"}, "10-03-1977", 1.0),
        (ValidateDate, {"fmt": r"%m-%d-%Y"}, "1977-10-04", 0.0),
        (ValidateDate, {"iso": r"%Y-%m-%d", "us": r"%m-%d-%Y"}, "10-05-1977", 1.0),
        (ValidateDate, {"iso": r"%Y-%m-%d", "us": r"%m-%d-%Y"}, "1977-10-06", 1.0),
        (ValidateEnum, {"allowed": ALLOWED}, "foo", 1.0),
        (ValidateEnum, {"allowed": ALLOWED}, "baz", 0.0),
        (ValidateFloat, None, "3.14", 1.0),
        (ValidateFloat, None, "3,14", 0.0),
        (ValidateFloat, {"decimal_character": ","}, "3.14", 0.0),
        (ValidateFloat, {"decimal_character": ","}, "3,14", 1.0),
        (ValidateFloat, {"decimal_character": "."}, "3.14", 1.0),
        (ValidateFloat, {"decimal_character": "."}, "3,14", 0.0),
        (ValidateInt, None, "-42", 1.0),
        (ValidateInt, None, "420", 1.0),
        (ValidateInt, None, "-42.0", 0.0),
        (ValidateInt, None, "forty-two", 0.0),
        (ValidateText, None, "forty-two", 0.6),
        (ValidateText, None, r'"forty-two', 0.4),
        (ValidateText, {"penalty": 0.1}, "forty-two", 0.9),
        (ValidateText, {"penalty": 0.1}, r'"forty-two', 0.1),
        (ValidateText, {"penalty": 0.5}, "forty-two", 1.0),
        (ValidateText, {"penalty": 0.5}, r'"forty-two', 0.0),
        (ValidateText, {"quote_char": r"'"}, r"'forty-two", 0.4),
        (ValidateText, {"quote_char": r"'"}, r'"forty-two', 0.6),
        (ValidateText, {"penalty": 0.1, "quote_char": r"'"}, r"'forty-two", 0.1),
        (ValidateText, {"penalty": 0.1, "quote_char": r"'"}, r'"forty-two', 0.9),
    ],
)
def test_validation(
    val_class: type[Validator],
    setup: dict[str, Any] | None,
    text: str,
    should_be: float,
):
    r"""Any non-raising version of text validation"""
    validator = val_class(**setup) if setup is not None else val_class()
    assert validator.validate(text) == should_be


@pytest.mark.parametrize(
    "val_class,setup,text,should_be",
    [
        (ValidateBool, None, "on", True),
        (ValidateBool, None, "off", False),
        (ValidateBool, BOOLEANS, "y", True),
        (ValidateBool, BOOLEANS, "n", False),
        (ValidateDate, None, "1977-10-02", date(1977, 10, 2)),
        (ValidateDate, {"fmt": r"%m-%d-%Y"}, "10-03-1977", date(1977, 10, 3)),
        (
            ValidateDate,
            {"iso": r"%Y-%m-%d", "us": r"%m-%d-%Y"},
            "10-05-1977",
            date(1977, 10, 5),
        ),
        (
            ValidateDate,
            {"iso": r"%Y-%m-%d", "us": r"%m-%d-%Y"},
            "1977-10-06",
            date(1977, 10, 6),
        ),
        (ValidateEnum, {"allowed": ALLOWED}, "foo", "foo"),
        (ValidateFloat, None, "3.14", 3.14),
        (ValidateFloat, {"decimal_character": ","}, "6,28", 6.28),
        (ValidateFloat, {"decimal_character": "."}, "9.42", 9.42),
        (ValidateInt, None, "-42", -42),
        (ValidateInt, None, "420", 420),
        (ValidateText, None, "forty-two", "forty-two"),
        (ValidateText, None, r'"forty-two', '"forty-two'),
    ],
)
def test_coercion(
    val_class: type[Validator],
    setup: dict[str, Any] | None,
    text: str,
    should_be: Any,
):
    r"""Any non-raising version of text validation"""
    validator = val_class(**setup) if setup is not None else val_class()
    assert validator.coerce(text) == should_be


def test_date_validator_with_just_args():
    "my snazzy paramerization can't handle this particular argument format"
    validator = ValidateDate(r"%m-%d-%Y")
    assert validator.validate("10-03-2021") == 1.0
    assert validator.validate("2022-10-04") == 0.0


def test_enum_validator_with_bad_coercion():
    "my snazzy paramerization can't handle this particular result"
    validator = ValidateEnum(ALLOWED)
    msg = "'Hork' not in ['bar', 'foo']"
    with pytest.raises(ValueError, match=escape(msg)):
        validator.coerce("Hork")
