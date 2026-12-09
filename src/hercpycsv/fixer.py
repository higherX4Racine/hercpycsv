## Copyright (C) 2026 by Higher Expectations for Racine County
r"""Guess at the least bad alignment of rows with delimiter or quote errors."""

from dataclasses import dataclass, field
from itertools import combinations, pairwise
from typing import Collection

from .scorekeeper import Scorekeeper
from .structures import Column

__all__ = ["Fixer", "State",]

@dataclass(frozen=True)
class State:
    r"""Compressed token merge information and its corresponding score"""

    score: float = -1.0
    indices: list[int] = field(default_factory=list)


@dataclass
class Fixer:
    r"""Use dynamic programming to match poorly-formatted csv rows to schemas

    Attributes
    ----------
    keeper: Scorekeeper
        Quantifies how well tokens fit into columns
    states: dict[tuple[int, int], State]
        A record of what the algorithm did
    best: State | None = None
        The end point of the algorithm
    """

    keeper: Scorekeeper = field(default_factory=Scorekeeper)
    states: dict[tuple[int, int], State] = field(default_factory=dict)
    best: State | None = None

    def _reset_states(self):
        r"""Clear the state dict and the best state, then recreate the origin"""
        self.best = None
        self.states.clear()
        self.states = {(0, 0): State(0.0, [0])}

    def _populate_states(self, columns: Collection[Column], tokens: list[str]):
        r"""Run the dynamic programming algorithm"""
        n_tokens = len(tokens)
        n_cols = len(columns)
        for c, spec in enumerate(columns, start=1):
            max_end = n_tokens - (n_cols - c)

            for start, end in combinations(range(c - 1, max_end + 1), 2):

                previous = self.states.get((c - 1, start))
                if previous is None:
                    continue

                total_score = previous.score + self.keeper(tokens[start:end], spec)

                current = self.states.get((c, end))

                if current is None or total_score > current.score:
                    self.states[(c, end)] = State(total_score, [*previous.indices, end])

    def _tie_together(self, tokens: list[str]) -> list[str]:
        if self.best is None or not self.best.indices:
            raise ValueError(f"No valid reconstruction for tokens: {tokens}")
        return [
            self.keeper.dialect.normalize_quotes(
                self.keeper.dialect.delimiter.join(tokens[start:end])
            )
            for start, end in pairwise(self.best.indices)
        ]

    def __call__(self, columns: Collection[Column], tokens: list[str]) -> list[str]:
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

        self._reset_states()
        self._populate_states(columns, tokens)
        self.best = self.states.get((len(columns), len(tokens)))
        return self._tie_together(tokens)
