## Copyright (C) 2026 by Higher Expectations for Racine County
r"""Cribbed from Google Gemini 4 Hydrogen"""

from datetime import datetime
import re


class Validator:
    r"""Generic class for examining how well a string matches a type"""

    def sanitize(self, text: str) -> str:
        r"""Possibly clean up an input. Defaults to `text.strip()`"""
        return text.strip()

    def evaluate(self, text: str) -> float:
        r"""Rate a string in [0.0, 1.0] based upon its match to a type"""
        return 1.0 if text else 0.0

    def __call__(self, text: str) -> float:
        r"""[0, 1], based upon how well a sanitized string matches a type"""
        return self.evaluate(self.sanitize(text))


class ValidateInt(Validator):
    r"""recognizes potentially signed integers"""

    def evaluate(self, text: str) -> float:
        return 1.0 if re.fullmatch(r"-?\d+", text) else 0.0


class ValidateFloat(Validator):
    r"""recognizes real numbers

    Parameters
    ----------
    decimal_character: str | None
        Defaults to decimal point but included to allow decimal commas
    """

    def __init__(self, decimal_character: str | None = None):
        if decimal_character is None:
            decimal_character = r"\."
        self._dc = decimal_character
        if self._dc == ".":
            self._dc = r"\."
        self._pattern = re.compile(rf"-?\d+({self._dc}\d+)?")

    def evaluate(self, text: str) -> float:
        return 1.0 if self._pattern.fullmatch(text) else 0.0


class ValidateDate(Validator):
    r"""Look for dates in an expected format

    Parameters
    ----------
    fmt: str | None
        A date fmt to look for, defaults to `r"%Y-%m-%d"`
    """

    def __init__(self, fmt: str | None = None):
        if fmt is None:
            fmt = r"%Y-%m-%d"
        self._fmt = fmt

    def evaluate(self, text: str) -> float:
        try:
            datetime.strptime(text, self._fmt)
            return 1.0
        except ValueError:
            return 0.0


class ValidateEnum(Validator):
    r"""Compare a text value to members of an enum.

    Parameters
    ----------
    allowed: set[str]
        The string values for members of an enum
    """

    def __init__(self, allowed: set[str]):
        self._value_set = allowed

    def evaluate(self, text: str) -> float:
        return 1.0 if text in self._value_set else 0.0


class ValidateText(Validator):
    r"""Base score for generic text; slightly penalize if it still has dangling outer quotes"""

    def __init__(self, quote_char: str | None = None, penalty: float | None = None):
        if quote_char is None:
            quote_char = r'"'
        if penalty is None:
            penalty = 0.4
        self._quote = quote_char
        if penalty < 0.5:
            self._good = 1.0 - penalty
            self._bad = penalty
        else:
            self._good = 1.0
            self._bad = 0.0

    def evaluate(self, text: str) -> float:
        if text.count(self._quote) % 2 != 0:
            return self._bad
        return self._good
