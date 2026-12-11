## Copyright (C) 2026 by Higher Expectations for Racine County
r"""Heavily refactored from a plan by Google Gemini 4 Hydrogen"""

from abc import ABC, abstractmethod
from datetime import date, datetime
from functools import lru_cache
from typing import final

__all__ = [
    "Column",
    "BoolColumn",
    "DateColumn",
    "EnumColumn",
    "FloatColumn",
    "IntColumn",
    "TextColumn",
    "TRUTHY",
    "FALSEY",
]


class Column[T](ABC):
    r"""Generic class for examining how well a string matches a type"""

    @staticmethod
    def datatype() -> type[T]:
        r"""Override for type introspection"""
        raise NotImplementedError("Please define this column's type")

    @abstractmethod
    def to_value(self, cleaned: str) -> T:
        r"""Override to cast a text value to this type."""

    def sanitize(self, text: str) -> str:
        r"""Possibly clean up an input. Defaults to ``text.strip()``"""
        return text.strip()

    @final
    def validate(self, text: str | None) -> float:
        r"""[0, 1], based upon how well a sanitized string matches a type"""
        if text is None:
            return 0
        cleaned = self.sanitize(text)
        try:
            self.to_value(cleaned)
            return 1.0
        except ValueError:
            return 0.0

    @final
    def coerce(self, text: str | None) -> T | None:
        "Coerce a sanitized string into a potentially different type."
        cleaned = "" if text is None else self.sanitize(text)
        if cleaned == "":
            return None
        return self.to_value(cleaned)


TRUTHY = frozenset(["true", "t", "yes", "y", "1", "on"])
r"""Values that count as ``True`` when appearing in a boolean-typed column."""

FALSEY = frozenset(["false", "f", "no", "n", "0", "off"])
r"""Values that count as ``False`` when appearing in a boolean-typed column."""


class BoolColumn(Column[bool]):
    r"""try to match an input with specific values for True or False

    Parameters
    ----------
    truthies: set[str] | None
        Values that should count as ``True``. Defaults to TRUTHY
    falsies: set[str] | None
        Values that should count as ``False``. Defaults to FALSEY

    Attributes
    ----------
    TRUTHY: set[str]
        Default text values that are equivalent to ``True``.
    FALSEY: set[str]
        Default text values that are equivalent to ``False``.
    """

    def __init__(
        self, truthies: set[str] | None = None, falsies: set[str] | None = None
    ):
        self._truthies = (
            TRUTHY
            if truthies is None
            else frozenset(self.sanitize(v) for v in truthies)
        )
        self._falsies = (
            FALSEY if falsies is None else frozenset(self.sanitize(v) for v in falsies)
        )

    @staticmethod
    def datatype() -> type[bool]:
        return bool

    def sanitize(self, text: str) -> str:
        return text.strip().lower()

    def to_value(self, cleaned: str) -> bool:
        r"""Convert text to True or False

        Parameters
        ----------
        text: str
            The text to convert to a Boolean value

        Returns
        -------
        bool | None: A boolean value equivalent to the text

        Raises
        ------
        ValueError: when text does not match the instances sets of known symbols.
        """
        if cleaned in self._truthies:
            return True
        if cleaned in self._falsies:
            return False
        raise ValueError(
            f"'{cleaned}' could not be parsed as either ``True`` or ``False``."
        )


class DateColumn(Column[date]):
    r"""Look for dates in an expected format

    Parameters
    ----------
    *fmts: str
        One or more date formats to look for, defaults to ``r"%Y-%m-%d"``
    """

    def __init__(self, *fmts: str):
        if not fmts:
            fmts = (r"%Y-%m-%d",)
        self._formats = tuple(fmts)

    @staticmethod
    def datatype() -> type[date]:
        return date

    def to_value(self, cleaned: str) -> date:
        r"""Step through the instance's formats and try to make a date.

        Parameters
        ----------
        text: str
            text to convert to a date

        Returns
        -------
        date: the date the text represents, or ``None`` for blanks

        Raises
        ------
        ValueError: if the date cannot be parsed by any of the instance's formats.
        """
        parsed = parse_date(cleaned, self._formats)
        if parsed is None:
            raise ValueError(
                f"'{cleaned!r}' did not match any expected format: {self._formats}"
            )
        return parsed


class EnumColumn(Column[str]):
    r"""Compare a text value to members of an enum.

    Parameters
    ----------
    *allowed: str
        The string values for members of an enum, in order
    """

    def __init__(self, *allowed: str):
        self._values = tuple(allowed)

    @staticmethod
    def datatype() -> type[str]:
        return str

    def to_value(self, cleaned: str) -> str:
        if cleaned not in self._values:
            raise ValueError(f"'{cleaned}' not in {sorted(self._values)}")
        return cleaned


class FloatColumn(Column[float]):
    r"""recognizes real numbers

    Parameters
    ----------
    decimal_character: str | None
        Defaults to decimal point but included to allow decimal commas
    """

    def __init__(self, decimal_character: str | None = None):
        if decimal_character is None:
            decimal_character = "."
        self._dc = decimal_character

    @staticmethod
    def datatype() -> type[float]:
        return float

    def to_value(self, cleaned: str) -> float:
        if self._dc == ".":
            return float(cleaned)
        if "." in cleaned:
            cleaned = cleaned.replace(".", self._dc)
        else:
            cleaned = cleaned.replace(self._dc, ".")
        return float(cleaned)


class IntColumn(Column[int]):
    r"""recognizes potentially signed integers"""

    @staticmethod
    def datatype() -> type[int]:
        return int

    def to_value(self, cleaned: str) -> int:
        return int(cleaned)


class TextColumn(Column[str]):
    r"""Strips whitespace but otherwise a no-op"""

    def __init__(self, is_free: bool = False, max_len: int = -1):
        self._is_free = is_free
        self._max_len = max_len

    @property
    def is_free_text(self) -> bool:
        r"""Free text columns are usually long and make useful token sponges"""
        return self._is_free

    @property
    def max_expected_len(self) -> int:
        r"""Some free text columns don't want to absorb too much text."""
        return self._max_len

    @staticmethod
    def datatype() -> type[str]:
        return str

    def to_value(self, cleaned: str) -> str:
        return cleaned


DATE_CACHE_SIZE = 4096
r"""How many distinct (text, formats) pairs to remember, valid or not."""


@lru_cache(maxsize=DATE_CACHE_SIZE)
def parse_date(cleaned: str, formats: tuple[str, ...]) -> date | None:
    r"""Try each format in order; ``None`` means none of them matched.

    Failures are cached too: the Fixer asks date columns to validate many
    strings that aren't dates, and ``lru_cache`` doesn't remember exceptions.
    """
    for fmt in formats:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None
