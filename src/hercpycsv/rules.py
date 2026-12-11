## Copyright (C) 2026 by Higher Expectations for Racine County
r"""rules for quantifying whether tokens should be lumped together"""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Protocol

from .column import Column, TextColumn
from .dialect import Dialect

__all__ = [
    "ScoringRule",
    "CountQDQ",
    "RegexQDQ",
    "PromoteAbsorbingDelimiters",
    "PromoteProse",
    "PunishLongText",
    "ScoreQuotes",
]



class ScoringRule(Protocol):  # pylint: disable=too-few-public-methods
    r"""Any callable that assigns a value to a token merge"""

    def __call__(self, merged: str, col: Column) -> float: ...


@dataclass(frozen=True, kw_only=True)
class RegexRule(ABC):
    r"""A rule that compiles one pattern from its dialect's quote and delimiter."""

    dialect: Dialect
    value: float
    _pattern: re.Pattern[str] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        q = re.escape(self.dialect.quotechar)
        d = re.escape(self.dialect.delimiter)
        object.__setattr__(self, "_pattern", re.compile(self.build_pattern(q, d)))

    @abstractmethod
    def build_pattern(self, q: str, d: str) -> str:
        r"""Return a regex; ``q`` and ``d`` are the escaped quote and delimiter."""

    @abstractmethod
    def __call__(self, merged: str, col: Column) -> float: ...


@dataclass(frozen=True, kw_only=True)
class PatternCounter(RegexRule, ABC):
    r"""Returns ``value`` times the number of matches."""

    def __call__(self, merged: str, col: Column) -> float:
        return self.value * len(self._pattern.findall(merged))


@dataclass(frozen=True, kw_only=True)
class PatternFinder(RegexRule, ABC):
    r"""Returns ``value`` if the pattern matches at least once."""

    def __call__(self, merged: str, col: Column) -> float:
        return self.value if self._pattern.search(merged) else 0.0


@dataclass(frozen=True, kw_only=True)
class RegexQDQ(PatternCounter):
    r"""Count quote-delimiter-quote joins, allowing whitespace and overlaps."""

    def build_pattern(self, q: str, d: str) -> str:
        return rf"(?={q}\s*{d}\s*{q})"


@dataclass(frozen=True, kw_only=True)
class PromoteProse(PatternFinder):
    r"""Bonus for merging when a delimiter is followed by whitespace."""

    def build_pattern(self, q: str, d: str) -> str:
        return rf"{d}\s"


@dataclass(frozen=True, kw_only=True)
class CountQDQ:
    r"""Count exact quote-delimiter-quote joins with ``str.count``."""

    dialect: Dialect
    value: float
    _needle: str = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        q, d = self.dialect.quotechar, self.dialect.delimiter
        object.__setattr__(self, "_needle", q + d + q)

    def __call__(self, merged: str, col: Column) -> float:
        return self.value * merged.count(self._needle)


@dataclass(frozen=True, kw_only=True)
class PromoteAbsorbingDelimiters:
    r"""Reward merges into free text; penalize merges into anything else."""

    dialect: Dialect
    reward: float
    penalty: float

    def __call__(self, merged: str, col: Column) -> float:
        if self.dialect.delimiter not in merged:
            return 0.0
        if isinstance(col, TextColumn) and col.is_free_text:
            return self.reward
        return self.penalty


@dataclass(frozen=True, kw_only=True)
class PunishLongText:
    r"""Apply a capped penalty when text exceeds ``max_expected_len``."""

    cap: float
    rate: float

    def __call__(self, merged: str, col: Column) -> float:
        if not isinstance(col, TextColumn) or col.max_expected_len < 1:
            return 0.0
        limit = col.max_expected_len
        if len(merged) <= limit:
            return 0.0
        return max(self.cap, (len(merged) - limit) / limit * self.rate)


@dataclass(frozen=True, kw_only=True)
class ScoreQuotes:
    r"""Reward quotes at both ends of a text cell; penalize a quote at only one."""

    dialect: Dialect
    reward: float
    penalty: float

    def __call__(self, merged: str, col: Column) -> float:
        if not isinstance(col, TextColumn):
            return 0.0
        q = self.dialect.quotechar
        starts_quoted = merged.startswith(q)
        ends_quoted = len(merged) >= 2 and merged.endswith(q)
        if starts_quoted and ends_quoted:
            return self.reward
        if starts_quoted != ends_quoted:
            return self.penalty
        return 0.0