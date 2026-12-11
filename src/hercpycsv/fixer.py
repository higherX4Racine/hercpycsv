## Copyright (C) 2026 by Higher Expectations for Racine County
r"""Guess at the least bad alignment of rows with delimiter or quote errors."""

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, field
from itertools import combinations, pairwise

from .column import Column
from .dialect import Dialect
from .rules import ScoringRule

__all__ = ["Fixer", "State"]


@dataclass(frozen=True)
class State:
    r"""Compressed token merge information and its corresponding score"""

    score: float = -1.0
    indices: list[int] = field(default_factory=list)


type StateMap = dict[tuple[int, int], State]


class Fixer:
    r"""Use dynamic programming to match poorly-formatted csv rows to schemas

    Parameters
    ----------
    dialect: Dialect
        a description of how the csv is encoded, e.g. delimiters and quote chars
    rules: Iterable[ScoringRule]
        functions for quantifying how well a token merge solves delimiter problems.
    """

    def __init__(self, dialect: Dialect, rules: Iterable[ScoringRule]):
        self._dialect = dialect
        self._rules = tuple(rules)

    def _populate_states(
        self, states: StateMap, columns: Collection[Column], tokens: Sequence[str]
    ):
        r"""Run the dynamic programming algorithm"""
        n_tokens = len(tokens)
        n_cols = len(columns)
        for c, column in enumerate(columns, start=1):
            max_end = n_tokens - (n_cols - c)

            for start, end in combinations(range(c - 1, max_end + 1), 2):

                previous = states.get((c - 1, start))
                if previous is None:
                    continue

                total_score = previous.score
                if end > start:
                    total_score += self.merge_score(
                        self.merge_and_squish(tokens[start:end]), column
                    )

                current = states.get((c, end))

                if current is None or total_score > current.score:
                    states[(c, end)] = State(total_score, [*previous.indices, end])

    def _tie_together(self, best: State, tokens: Sequence[str]) -> list[str]:
        r"""an unnecessarily but aesthetically pleasingly isolated subroutine"""
        return [
            self._dialect.normalize_quotes(
                self._dialect.delimiter.join(tokens[start:end])
            )
            for start, end in pairwise(best.indices)
        ]

    def __call__(self, columns: Collection[Column], tokens: Sequence[str]) -> list[str]:
        """Merge ``tokens`` into ``len(schema)`` fields to maximize type validation scores.

        Parameters
        ----------
        columns: Collection[Column]
            values from a list or ordered dict of column objects
        tokens: list[str]
            these tokens don't fit neatly into the categories defined by ``columns``.

        Returns
        -------
        list[str]: new tokens that match the categories of ``columns``.
        """

        # Clear the state dict and the best state, then recreate the origin"""
        states: StateMap = {(0, 0): State(0.0, [0])}
        self._populate_states(states, columns, tokens)
        best = states.get((len(columns), len(tokens)))
        if best is None or not best.indices:
            raise ValueError(f"No valid reconstruction for tokens: {tokens}")
        return self._tie_together(best, tokens)

    def merge_score(self, merged: str, col: Column) -> float:
        r"""Scores a contiguous slice of raw tokens for a specific column,

        factoring in type validation, quote boundaries, and prose spacing.
        """

        score = col.validate(merged)

        if score <= 0.0:
            return score

        for rule in self._rules:
            score += rule(merged, col)

        return score

    def merge_and_squish(self, raw_tokens: Sequence[str]) -> str:
        r"""Concatenate the tokens and then squish whitespace."""

        return " ".join(self._dialect.delimiter.join(raw_tokens).split())
