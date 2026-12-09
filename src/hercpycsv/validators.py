## Copyright (C) 2026 by Higher Expectations for Racine County
r"""Cribbed from Google Gemini 4 Hydrogen"""

from abc import (
    ABC,
    abstractmethod,
)
from collections.abc import Collection
from datetime import (
    date,
    datetime,
)
import re

__all__ = [
    "Validator",
    "ValidateBool",
    "ValidateDate",
    "ValidateEnum",
    "ValidateFloat",
    "ValidateText",
    "TRUTHY",
    "FALSEY",

]
class Validator[T](ABC):
    r"""Generic class for examining how well a string matches a type"""

    def sanitize(self, text: str) -> str:
        r"""Possibly clean up an input. Defaults to ``text.strip()``"""
        return text.strip()

    @abstractmethod
    def evaluate(self, text: str) -> float:
        r"""Rate a string in [0.0, 1.0] based upon its match to a type"""

    def validate(self, text: str) -> float:
        r"""[0, 1], based upon how well a sanitized string matches a type"""
        return self.evaluate(self.sanitize(text))

    @abstractmethod
    def coerce(self, text: str) -> T:
        "Coerce a sanitized string into a potentially different type."


TRUTHY: set[str] = {
    "true",
    "t",
    "yes",
    "y",
    "1",
    "on",
}
r"""Values that count as ``True`` when appearing in a boolean-typed column."""

FALSEY: set[str] = {
    "false",
    "f",
    "no",
    "n",
    "0",
    "off",
    "",
}
r"""Values that count as ``False`` when appearing in a boolean-typed column."""


class ValidateBool(Validator[bool]):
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
        self._truthies = TRUTHY if truthies is None else truthies
        self._falsies = FALSEY if falsies is None else falsies

    def sanitize(self, text: str) -> str:
        return text.strip().lower()

    def to_bool(self, text: str) -> bool:
        r"""Convert text to True or False

        Parameters
        ----------
        text: str
            The text to convert to a Boolean value

        Returns
        -------
        bool: True or False based upon whole-string matching.

        Raises
        ------
        ValueError: when text does not match the instances sets of known symbols.
        """
        if text in self._truthies:
            return True
        elif text in self._falsies:
            return False
        raise ValueError(f"'{text}' could not be parsed as either ``True`` or ``False``.")

    def evaluate(self, text: str) -> float:
        r"""Rate a string in [0.0, 1.0] based upon its match to a type"""
        try:
            self.to_bool(text)
            return 1.0
        except ValueError:
            return 0.0

    def coerce(self, text: str) -> bool:
        return self.to_bool(self.sanitize(text))


class ValidateDate(Validator[date]):
    r"""Look for dates in an expected format

    Parameters
    ----------
    args: str
        One or more date formats to look for, defaults to ``r"%Y-%m-%d"``
    """

    def __init__(self, *args: str, **kwargs: str):
        if not args and not kwargs:
            args = (r"%Y-%m-%d",)
        elif not kwargs:
            kwargs = {}

        self._formats: tuple[str, ...] = tuple(args) + tuple(kwargs.values())

    def to_date(self, text: str) -> date:
        r"""Step through the instance's formats and try to make a date.

        Parameters
        ----------
        text: str
            text to convert to a date

        Returns
        -------
        date: the date the text represents

        Raises
        ------
        ValueError: if the date cannot be parsed by any of the instance's formats.
        """
        for fmt in self._formats:
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue
        raise ValueError(
            f"'{text!r}' did not match any expected format: {self._formats}"
        )

    def evaluate(self, text: str) -> float:
        try:
            self.to_date(text)
            return 1.0
        except ValueError:
            return 0.0

    def coerce(self, text: str) -> date:
        return self.to_date(self.sanitize(text))


class ValidateEnum(Validator[str]):
    r"""Compare a text value to members of an enum.

    Parameters
    ----------
    allowed: list[str]
        The string values for members of an enum, in order
    """

    def __init__(self, allowed: Collection[str]):
        self._values = frozenset(allowed)

    def evaluate(self, text: str) -> float:
        return 1.0 if text in self._values else 0.0

    def coerce(self, text: str) -> str:
        cleaned = self.sanitize(text)
        if cleaned not in self._values:
            raise ValueError(f"'{cleaned}' not in {sorted(self._values)}")
        return cleaned


class ValidateFloat(Validator[float]):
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
        escaped = re.escape(decimal_character)
        self._pattern = re.compile(rf"-?\d+({escaped}\d+)?")

    def evaluate(self, text: str) -> float:
        return 1.0 if self._pattern.fullmatch(text) else 0.0

    def coerce(self, text: str) -> float:
        cleaned = self.sanitize(text)
        if self._dc != ".":
            cleaned = cleaned.replace(self._dc, ".")
        return float(cleaned)


class ValidateInt(Validator[int]):
    r"""recognizes potentially signed integers"""

    def evaluate(self, text: str) -> float:
        return 1.0 if re.fullmatch(r"-?\d+", text) else 0.0

    def coerce(self, text: str) -> int:
        return int(self.sanitize(text))


class ValidateText(Validator[str]):
    r"""Check for and penalize unmatched quotes.

    Parameters
    ----------
    quote_char: str | None
        Defaults to double quote, but you can set it to what you need
    penalty: float | None
        Defaults to 0.4. Penalties outside of [0, 0.5) are coerced to 0
    """

    def __init__(self, quote_char: str | None = None, penalty: float | None = None):
        if quote_char is None:
            quote_char = r'"'
        if penalty is None:
            penalty = 0.4
        self._quote = quote_char
        if 0 <= penalty < 0.5:
            self._good = 1.0 - penalty
            self._bad = penalty
        else:
            self._good = 1.0
            self._bad = 0.0

    def evaluate(self, text: str) -> float:
        r"""Base score for generic text; slightly penalize if it still has dangling outer quotes"""
        if text.count(self._quote) % 2 != 0:
            return self._bad
        return self._good

    def coerce(self, text: str) -> str:
        return self.sanitize(text)
