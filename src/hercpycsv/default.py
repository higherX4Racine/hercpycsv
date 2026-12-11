## Copyright (C) 2026 by Higher Expectations for Racine County
r"""out-of-the-box settings that worked during development."""

from .dialect import Dialect
from .rules import (
    ScoringRule,
    CountQDQ,
    PromoteAbsorbingDelimiters,
    PromoteProse,
    PunishLongText,
    ScoreQuotes,
)

__all__ = ["build_standard_rules"]


def build_standard_rules(dialect: Dialect) -> list[ScoringRule]:
    r"""These are the rules and weights that Gemini came up with."""
    return [
        ScoreQuotes(dialect=dialect, reward=0.40, penalty=-0.40),
        PromoteAbsorbingDelimiters(dialect=dialect, reward=0.40, penalty=-0.60),
        CountQDQ(dialect=dialect, value=-0.80),
        PromoteProse(dialect=dialect, value=0.25),
        PunishLongText(cap=-0.50, rate=-0.30),
    ]
