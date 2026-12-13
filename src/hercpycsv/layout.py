## Copyright (C) 2026 by Higher Expectations for Racine County
r"""Descriptions of column names and types"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import islice
from typing import Self

from .column import Schema
from .dialect import Dialect

__all__ = [
    "Layout",
    "NumberedLine",
    "Schema",
]


type NumberedLine = tuple[int, Sequence[str]]
r"""A line number and the raw tokens read from that line."""


@dataclass(frozen=True)
class Layout:
    r"""which columns a csv has and whether there is a header

    Attributes
    ----------
    schema: Schema
        a dictionary of Column objects
    has_header: bool = True
        most csvs have headers but it's not universal.
    header_search: int = 1
        how many non-blank rows to examine for the header before giving up.
        The default of 1 means the first non-blank row must be the header.

    Notes
    -----
    Header names match schema keys without regard to case, so when there is
    a header, no two keys of the schema may differ only by case. Parsed rows always use the
    schema's spelling of each name.
    """

    schema: Schema
    has_header: bool = True
    header_search: int = 1

    def __post_init__(self) -> None:
        if self.header_search < 1:
            raise ValueError(f"header_search must be at least 1, not {self.header_search}")
        if self.has_header and len(self._keys_by_lower_name) != len(self.schema):
            lowered = [name.lower() for name in self.schema]
            clashing = sorted(name for name in self.schema if lowered.count(name.lower()) > 1)
            raise ValueError(f"Schema keys must differ by more than case: {clashing}")

    @property
    def _keys_by_lower_name(self) -> dict[str, str]:
        return {name.lower(): name for name in self.schema}

    def match_header(self, names: Sequence[str]) -> Self | None:
        r"""Reorder the schema to follow ``names``, if they are its keys in any case.

        Parameters
        ----------
        names: Sequence[str]
            cleaned column names, in the order the file has them

        Returns
        -------
        Layout | None
            a copy whose schema follows ``names``, or None when ``names`` is
            not a rearrangement of the schema's keys. The copy keeps the
            schema's spelling of each key.
        """
        keys = self._keys_by_lower_name
        lowered = [name.lower() for name in names]
        # equal lengths plus equal sets means no duplicates, nothing missing
        if len(lowered) != len(keys) or set(lowered) != keys.keys():
            return None
        return replace(self, schema={keys[name]: self.schema[keys[name]] for name in lowered})

    def find_header(self, rows: Iterator[NumberedLine], dialect: Dialect) -> Self:
        r"""Consume rows from ``rows`` until one matches the schema's names.

        The caller keeps iterating the same ``rows`` afterward, so the header
        and anything before it are never treated as data.

        Parameters
        ----------
        rows: Iterator[NumberedLine]
            line numbers and raw tokens, with blank lines already removed
        dialect: Dialect
            used to strip quotes from the header names

        Returns
        -------
        Layout
            This layout when there is no header, or a copy whose schema
            follows the order of the header row.

        Raises
        ------
        ValueError: no row among the first ``header_search`` matched.
        """
        if not self.has_header:
            return self

        last: NumberedLine | None = None
        for last in islice(rows, self.header_search):
            names = [dialect.normalize_quotes(token) for token in last[1]]
            if (matched := self.match_header(names)) is not None:
                return matched

        raise ValueError(self._no_header_message(last, dialect))

    def _no_header_message(self, last: NumberedLine | None, dialect: Dialect) -> str:
        searched = f"the first {self.header_search} non-blank row(s)"
        if last is None:
            return f"No header found: the file ended before {searched}"
        line_num, tokens = last
        names = [dialect.normalize_quotes(token) for token in tokens]
        lowered = [name.lower() for name in names]
        keys = self._keys_by_lower_name
        missing = [key for lower, key in keys.items() if lower not in lowered]
        unexpected = [name for name in names if name.lower() not in keys]
        duplicated = sorted({name for name in names if lowered.count(name.lower()) > 1})
        details = [
            f"{label}: {found}"
            for label, found in (
                ("missing", missing),
                ("unexpected", unexpected),
                ("duplicated", duplicated),
            )
            if found
        ]
        return (
            f"No header found in {searched}; "
            f"line {line_num} was {names} ({'; '.join(details)})"
        )
