## Copyright (C) 2026 by Higher Expectations for Racine County
r"""parse csv-like data lines with a known schema"""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from csv import reader as CsvReader, QUOTE_NONE
from typing import Any

from .dialect import Dialect
from .fixer import Fixer
from .layout import Layout, NumberedLine, Schema
from .rules import ScoringRule

__all__ = [
    "Parser",
    "Row",
]

type Row = Mapping[str, Any]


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
        if not rules:
            raise ValueError("You need some rules!")
        self._dialect = dialect
        self._layout = layout
        self._fixer = Fixer(dialect, [*rules])

    def build_reader(self, lines: Iterable[str]) -> Iterable[Sequence[str]]:
        r"""QUOTE_NONE prevents an unclosed quote from corrupting subsequent rows"""
        return CsvReader(lines, delimiter=self._dialect.delimiter, quoting=QUOTE_NONE)

    def numbered_lines(self, lines: Iterable[str]) -> Iterator[NumberedLine]:
        r"""Yield each non-blank line's tokens with its 1-based line number"""
        for line_num, tokens in enumerate(self.build_reader(lines), start=1):
            if tokens:
                yield line_num, tokens

    def __call__(self, lines: Iterable[str]) -> Iterable[Row]:
        r"""Yield a dictionary of typed values from each delimited string

        When the layout has a header, the layout reads rows from the same
        iterator until it finds the header, and the columns follow the
        header's order from then on.

        Parameters
        ----------
        lines: Iterable[str]
            a text file or list of strings, hopefully in csv format.

        Yields
        ------
        Row: a dict with column names as keys and parsed Python data as values.
        """
        numbered_lines = self.numbered_lines(lines)
        schema = self._layout.find_header(numbered_lines, self._dialect).schema
        expected_cols = len(self._layout.schema)

        for line_num, raw_tokens in numbered_lines:
            if len(raw_tokens) < expected_cols:
                # Edge case: too few tokens (e.g., embedded unescaped newline)
                msg = " ".join(
                    [
                        f"Line {line_num} has fewer columns",
                        f"({len(raw_tokens)}) than expected",
                        f"({expected_cols}): {raw_tokens}",
                    ]
                )
                raise ValueError(msg)

            try:
                if len(raw_tokens) == expected_cols:
                    # Fast path: exact column count
                    tokens = [self._dialect.normalize_quotes(t) for t in raw_tokens]
                else:
                    # Recovery path: too many tokens due to unescaped delimiters
                    tokens = self._fixer(schema.values(), raw_tokens)
                row = self.apply_schema(tokens, schema)
            except ValueError as err:
                err.add_note(f"while parsing line {line_num}")
                raise

            yield row

    @staticmethod
    def apply_schema(tokens: Sequence[str], schema: Schema) -> dict[str, Any]:
        r"""Coerce each string in ``tokens`` to a python data type.

        Parameters
        ----------
        tokens: Sequence[str]
            a list of strings e.g. from csv.Reader
        schema: Schema
            names and columns, in the order this file has them

        Returns
        -------
        dict[str, Any]
            Parsed values with field names, like from csv.DictReader
        """
        row = {}
        for (name, col), token in zip(schema.items(), tokens, strict=True):
            try:
                row[name] = col.coerce(token)
            except ValueError as err:
                err.add_note(f"in column {name!r}")
                raise
        return row
