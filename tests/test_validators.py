from typing import Any

import pytest

from hercpycsv.validators import (
    Validator,
    ValidateDate,
    ValidateEnum,
    ValidateFloat,
    ValidateInt,
    ValidateText,
)

ALLOWED: set[str] = {"foo", "bar"}


@pytest.mark.parametrize(
    "val_class,setup,text,should_be",
    [
        (Validator, None, "", 0.0),
        (Validator, None, "hello, world", 1.0),
        (ValidateDate, None, "10-03-1977", 0.0),
        (ValidateDate, None, "1977-10-30", 1.0),
        (ValidateDate, {"fmt": r"%m-%d-%Y"}, "10-03-1977", 1.0),
        (ValidateDate, {"fmt": r"%m-%d-%Y"}, "1977-10-30", 0.0),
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
    validator = val_class(**setup) if setup is not None else val_class()
    assert validator(text) == should_be
