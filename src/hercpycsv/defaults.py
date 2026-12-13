## Copyright (C) 2026 by Higher Expectations for Racine County
r"""out-of-the-box settings that worked during development."""

from datetime import date

from .dialect import Dialect
from .formatting import Formatter
from .rules import (
    ScoringRule,
    CountQDQ,
    PromoteAbsorbingDelimiters,
    PromoteProse,
    PunishLongText,
    ScoreQuotes,
)

__all__ = [
    "build_standard_rules",
    "STANDARD_FORMATTERS",
    "TRUTHY",
    "FALSEY",
]


def build_standard_rules(dialect: Dialect) -> list[ScoringRule]:
    r"""These are the rules and weights that Gemini came up with."""
    return [
        ScoreQuotes(dialect=dialect, reward=0.40, penalty=-0.40),
        PromoteAbsorbingDelimiters(dialect=dialect, reward=0.40, penalty=-0.60),
        CountQDQ(dialect=dialect, value=-0.80),
        PromoteProse(dialect=dialect, value=0.25),
        PunishLongText(cap=-0.50, rate=-0.30),
    ]


STANDARD_FORMATTERS: dict[type, Formatter] = {
    k: Formatter(alignment=a)
    for k, a in [
        (bool, "l"),  # this has to go first or it will get swallowed by int
        (date, "r"),
        (float, "r"),
        (int, "r"),  # this has to go after bool or it will swallow them
        (str, "l"),
    ]
}
r"""Western spreadsheets usually align typed cells these ways."""

TRUTHY = frozenset(["true", "t", "yes", "y", "1", "on"])
r"""Values that count as ``True`` when appearing in a boolean-typed column."""

FALSEY = frozenset(["false", "f", "no", "n", "0", "off"])
r"""Values that count as ``False`` when appearing in a boolean-typed column."""
