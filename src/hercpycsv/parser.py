## Copyright (C) 2026 by Higher Expectations for Racine County
r"""parse csv-like data lines with a known schema"""

from collections.abc import Iterable, Sequence
from csv import reader as CsvReader, QUOTE_NONE
from typing import Any

from .default import build_standard_rules
from .dialect import Dialect
from .fixer import Fixer
from .layout import Layout
from .rules import ScoringRule

__all__ = [
    "Parser",
    "RowDict",
]

type RowDict = tuple[int, dict[str, Any]]


class Parser:
    r"""Create python-valued data from csv strings, handling bad quoting

    Parameters
    ----------
    dialect: Dialect
        a description of how the csv is encoded, e.g. delimiters and quote chars
    layout: Layout
        The spatial layout of the csv file's data
    *rules: ScoringRules
        numeric rating algorithms for fixing malformed data rows
    """

    def __init__(self, dialect: Dialect, layout: Layout, *rules: ScoringRule):
        self._dialect = dialect
        self._layout = layout
        self._fixer = Fixer(
            dialect,
            [*rules] if rules else build_standard_rules(dialect),
        )


    def build_reader(self, lines: Iterable[str]) -> Iterable[Sequence[str]]:
        r"""QUOTE_NONE prevents an unclosed quote from corrupting subsequent rows"""
        return CsvReader(lines, delimiter=self._dialect.delimiter, quoting=QUOTE_NONE)


    def __call__(self, lines: Iterable[str]) -> Iterable[RowDict]:
        r"""Yield a dictionary of typed values from each delimited string

        Parameters
        ----------
        lines: Iterable[str]
            a text file or list of strings, hopefully in csv format.

        Yields
        ------
        dict[str, Any]: the same data parsed into named Python values.
        """
        expected_cols = len(self._layout.schema)
        reader = self.build_reader(lines)

        for line_num, raw_tokens in enumerate(reader, start=1):
            if not raw_tokens:
                continue

            # Fast path: exact column count
            if len(raw_tokens) == expected_cols:
                yield (
                    line_num,
                    self.apply_schema(
                        [self._dialect.normalize_quotes(t) for t in raw_tokens]
                    ),
                )
                continue

            # Recovery path: too many tokens due to unescaped delimiters
            if len(raw_tokens) > expected_cols:
                yield line_num, self.apply_schema(
                    self._fixer(self._layout.schema.values(), raw_tokens)
                )
                continue

            # Edge case: too few tokens (e.g., embedded unescaped newline)
            msg = " ".join(
                [
                    f"Line {line_num} has fewer columns",
                    f"({len(raw_tokens)}) than expected",
                    f"({expected_cols}): {raw_tokens}",
                ]
            )
            raise ValueError(msg)

    def apply_schema(self, tokens: list[str]) -> dict[str, Any]:
        r"""Coerce each string in ``tokens`` to a python data type.

        This uses the instance's own schema to provide names and data types.

        Parameters
        ----------
        tokens: list[str]
            a list of strings e.g. from csv.Reader

        Returns
        -------
        dict[str, Any]: parsed values with field names, like from csv.DictReader
        """
        return {
            name: col.coerce(token)
            for (name, col), token in zip(self._layout.schema.items(), tokens, strict=True)
        }
