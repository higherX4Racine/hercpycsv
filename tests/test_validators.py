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

ALLOWED: tuple[str,...] = ("foo", "bar")
BOOLEANS: dict[str, set[str]] = {"truthies": {"t", "y"}, "falsies": {"f", "n"}}


@pytest.fixture(scope="function")
def build_validator():
    def func(val_class: type[Validator[Any]], setup: Any) -> Validator[Any]:
        if isinstance(setup, tuple):
            return val_class(*setup)
        if isinstance(setup, dict):
            return val_class(**setup)
        return val_class()

    return func


@pytest.mark.parametrize(
    "setup,text,should_be",
    [
        (None, "on", 1.0),
        (None, "off", 1.0),
        (BOOLEANS, "1", 0.0),
        (BOOLEANS, "y", 1.0),
        (None, "", 0.0),
        (None, None, 0.0),
    ],
)
def test_validate_bool(build_validator, setup, text, should_be):
    validator = build_validator(ValidateBool, setup)
    assert validator.validate(text) == should_be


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
def test_validate_date(build_validator, setup, text, should_be):
    validator = build_validator(ValidateDate, setup)
    assert validator.validate(text) == should_be


@pytest.mark.parametrize("text,should_be", [("foo", 1.0), ("baz", 0.0)])
def test_validate_enum(text, should_be):
    validator = ValidateEnum(*ALLOWED)
    assert validator.validate(text) == should_be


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
    validator = ValidateFloat(setup)
    assert validator.validate(text) == should_be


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
    validator = ValidateInt()
    assert validator.validate(text) == should_be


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
    validator = ValidateText()
    assert validator.validate(text) == should_be


@pytest.mark.parametrize(
    "val_class,setup,text,should_be",
    [
        (ValidateBool, None, "on", True),
        (ValidateBool, None, "off", False),
        (ValidateBool, BOOLEANS, "y", True),
        (ValidateBool, BOOLEANS, "n", False),
        (ValidateDate, None, "1977-10-02", date(1977, 10, 2)),
        (ValidateDate, None, None, None),
        (ValidateDate, (r"%m-%d-%Y",), "10-03-1977", date(1977, 10, 3)),
        (
            ValidateDate,
            (r"%m-%d-%Y", r"%Y-%m-%d"),
            "10-05-1977",
            date(1977, 10, 5),
        ),
        (
            ValidateDate,
            (r"%m-%d-%Y", r"%Y-%m-%d"),
            "1977-10-06",
            date(1977, 10, 6),
        ),
        (ValidateEnum, ALLOWED, "foo", "foo"),
        (ValidateFloat, None, "3.14", 3.14),
        (ValidateFloat, (",",), "-6,28", -6.28),
        (ValidateFloat, (".",), "-9.42", -9.42),
        (ValidateInt, None, "-42", -42),
        (ValidateInt, None, "420", 420),
        (ValidateText, None, "forty-two", "forty-two"),
        (ValidateText, None, r'"forty-two', '"forty-two'),
    ],
)
def test_coercion(
    build_validator,
    val_class: type[Validator],
    setup: dict[str, Any] | None,
    text: str,
    should_be: Any,
):
    r"""Any non-raising version of text validation"""
    validator = build_validator(val_class, setup)
    assert validator.coerce(text) == should_be


def test_date_validator_with_just_args():
    "my snazzy paramerization can't handle this particular argument format"
    validator = ValidateDate(r"%m-%d-%Y")
    assert validator.validate("10-03-2021") == 1.0
    assert validator.validate("2022-10-04") == 0.0


def test_enum_validator_with_bad_coercion():
    "my snazzy paramerization can't handle this particular result"
    validator = ValidateEnum(*ALLOWED)
    msg = "'Hork' not in ['bar', 'foo']"
    with pytest.raises(ValueError, match=escape(msg)):
        validator.coerce("Hork")
