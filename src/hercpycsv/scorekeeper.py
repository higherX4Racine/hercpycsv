## Copyright (C) 2026 by Higher Expectations for Racine County
r"""Quantify how well a row reconstruction matches a schema"""

from dataclasses import (
    dataclass,
    field,
)
from itertools import pairwise
from typing import NamedTuple

from .dialect import Dialect
from .structures import (
    Column,
    TextFeatures,
)

__all__ = [
    "ScoringOptions",
    "Scorekeeper",
]


class ScoringOptions(NamedTuple):
    r"""This heuristic uses a lot of parameters."""

    empty_cell_score: float = -1.00
    bounded_by_quotes: float = 0.40
    unmatched_quotes: float = (
        -0.40
    )  # increase if behavior changed by taking this away from ValidateText
    merge_into_strict_column: float = -0.60
    absorb_extra_delimiters: float = 0.40
    merge_across_quote_delim_quote: float = -0.80
    merge_when_comma_space: float = 0.25
    overflow_ratio_slope: float = -0.30
    overflow_penalty_cap: float = -0.50


@dataclass(frozen=True)
class Scorekeeper:
    r"""Logic for rating how well some extra tokens lump into a single field."""

    dialect: Dialect = field(default_factory=Dialect)
    options: ScoringOptions = field(default_factory=ScoringOptions)

    def __call__(self, raw_tokens: list[str], col: Column) -> float:
        r"""Scores a contiguous slice of raw tokens for a specific column,

        factoring in type validation, quote boundaries, and prose spacing.
        """
        if not raw_tokens:
            return self.options.empty_cell_score

        raw_merged = self.dialect.delimiter.join(raw_tokens)
        cleaned = self.dialect.normalize_quotes(raw_merged)

        score = col.validator.validate(cleaned)

        if score <= 0.0:
            return score

        return (
            score
            + self.score_quote_boundaries(raw_merged, col)
            + self.score_internal_boundaries(raw_tokens, col.text_features)
            + self.score_length_of_text(cleaned, col.text_features)
        )

    def score_quote_boundaries(self, raw_merged: str, col: Column) -> float:
        r"""Reward matching outer quotes and penalize half-open quotes."""
        stripped_raw = raw_merged.strip()
        left_ends_q = stripped_raw.startswith(self.dialect.quotechar)
        right_starts_q = (
            stripped_raw.endswith(self.dialect.quotechar) and len(stripped_raw) >= 2
        )

        if col.text_features:
            if left_ends_q and right_starts_q:
                return self.options.bounded_by_quotes
            if left_ends_q ^ right_starts_q:
                return self.options.unmatched_quotes
        return 0.0

    def score_internal_boundaries(
        self, raw_tokens: list[str], features: TextFeatures | None
    ) -> float:
        r"""Score the internal joins when multiple tokens are merged into one cell."""

        if len(raw_tokens) <= 1:
            return 0.0

        if features is None or not features.is_free_text:
            # Strongly discourage merging into strict columns
            return self.options.merge_into_strict_column

        # Base bonus for absorbing extra delimiters in free text
        score = self.options.absorb_extra_delimiters

        for left, right in pairwise(raw_tokens):

            left_ends_quoted = left.rstrip().endswith(self.dialect.quotechar)
            ends_quoted = right.lstrip().startswith(self.dialect.quotechar)
            # Heavy penalty if we merged across an explicit quote-delimiter-quote boundary
            # e.g., left ends with ``"`` and right starts with ``"`` -> ``"Field A","Field B"`
            if left_ends_quoted and ends_quoted:
                score += self.options.merge_across_quote_delim_quote

            # Bonus to merging when an unescaped comma is followed by a space (", ")
            if self.dialect.delimiter == "," and right.startswith(" "):
                score += self.options.merge_when_comma_space
        return score

    def score_length_of_text(
        self, cleaned: str, features: TextFeatures | None
    ) -> float:
        r"""Apply a capped penalty when text exceeds ``max_expected_len``."""
        charlimit = features.max_expected_len if features else -1

        if charlimit < 1 or len(cleaned) <= charlimit:
            return 0.0

        overflow_ratio = (len(cleaned) - charlimit) / charlimit
        return max(
            self.options.overflow_penalty_cap,
            overflow_ratio * self.options.overflow_ratio_slope,
        )
