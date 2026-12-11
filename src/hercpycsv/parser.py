## Copyright (C) 2026 by Higher Expectations for Racine County
r"""parse csv-like data lines with a known schema"""

from collections.abc import Generator, Iterable
from csv import reader as CsvReader, QUOTE_NONE
from dataclasses import dataclass, field
from typing import Any

from .fixer import Fixer
from .structures import Schema

__all__ = [
    "Parser",
    "RowDict",
]

type RowDict = tuple[int, dict[str, Any]]


@dataclass(frozen=True)
class Parser:
    r"""Create python-valued data from csv strings, handling bad quoting

    Attributes
    ----------
    schema: dict[str, Column]
        The csv file's column names and types
    fixer: Fixer
        Guesses how to compensate for bad quotechars and delimiters.
    """

    schema: Schema
    fixer: Fixer = field(default_factory=Fixer)

    def __call__(self, lines: Iterable[str]) -> Generator[RowDict, None, None]:
        r"""Yield a dictionary of typed values from each delimited string

        Parameters
        ----------
        lines: Iterable[str]
            a text file or list of strings, hopefully in csv format.

        Yields
        ------
        dict[str, Any]: the same data parsed into named Python values.
        """
        dialect = self.fixer.keeper.dialect
        expected_cols = len(self.schema)
        # QUOTE_NONE prevents an unclosed quote from corrupting subsequent rows
        reader = CsvReader(lines, delimiter=dialect.delimiter, quoting=QUOTE_NONE)

        for line_num, raw_tokens in enumerate(reader, start=1):
            if not raw_tokens:
                continue

            # Fast path: exact column count
            if len(raw_tokens) == expected_cols:
                yield (
                    line_num,
                    self.apply_schema(
                        [dialect.normalize_quotes(t) for t in raw_tokens]
                    ),
                )
                continue

            # Recovery path: too many tokens due to unescaped delimiters
            if len(raw_tokens) > expected_cols:
                yield line_num, self.apply_schema(
                    self.fixer(self.schema.values(), raw_tokens)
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
            name: col.validator.coerce(token)
            for (name, col), token in zip(self.schema.items(), tokens, strict=True)
        }
