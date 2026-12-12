## Copyright (C) 2026 by Higher Expectations for Racine County
r"""an example, that spun out of control, of exporting parsed data."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, NamedTuple

from .formatting import Formatter

type Row = Mapping[str, Any]


class ColumnSettings(NamedTuple):
    r"""a column's width and formatter"""

    formatter: Formatter
    width: int


@dataclass(frozen=True)
class OutputDialect:
    r"""characters to fill at different points along table construction"""

    endchar: str = "|"
    delimiter: str = "|"
    hrulechar: str = "-"
    padchar: str = " "
    newline: str = "\n"

    def __post_init__(self):
        if len(self.delimiter) != 1:
            raise ValueError(
                f"The delimiter must be a single character, not '{self.delimiter}'."
            )
        if len(self.padchar) != 1:
            raise ValueError(
                f"The padchar must be a single character, not '{self.padchar}'."
            )
        if len(self.hrulechar) > 1:
            msg = f"There must be 0 or 1 horizontal rule character(s), not '{self.hrulechar}'."
            raise ValueError(msg)


def _first_values(rows: Iterable[Row]) -> dict[str, Any]:
    r"""Each column's first value that isn't None, keyed in order of first appearance."""
    found: dict[str, Any] = {}
    for row in rows:
        for key, value in row.items():
            if found.get(key) is None:
                found[key] = value
    return found


@dataclass(frozen=True, kw_only=True)
class TableWriter:
    r"""Write a bunch of header-keyed rows into a table"""

    choices: Mapping[type, Formatter]
    dialect: OutputDialect = field(default_factory=OutputDialect)
    settings: dict[str, ColumnSettings] = field(init=False, default_factory=dict)

    def __call__(self, rows: Iterable[Row]) -> str:
        r"""write out"""
        str_rows = self.first_pass_through_rows(rows)

        if not self.settings:
            return self.dialect.newline

        newline = self.dialect.newline
        header = self._build_header()
        hrule = self._build_horiz_rule() if self.dialect.hrulechar else None
        body = newline.join([self._build_body_line(row) for row in str_rows])
        everything = [x for x in [header, hrule, body] if x is not None]
        return newline.join(everything) + newline

    # The first pass finds column widths

    def first_pass_through_rows(self, rows: Iterable[Row]) -> list[list[str]]:
        r"""create column setting info while making cell values into strings"""

        rows = list(rows)
        self.initialize_with(_first_values(rows))
        return list(self.first_row_touch(row) for row in rows)

    def first_row_touch(self, row: Row) -> list[str]:
        r"""Find every expected item in the row and format it without justification

        side effects include
        - updating widths
        - putting all rows in the same column order as the first row

        """
        results: list[str] = []
        for k, column in self.settings.items():
            obj = row.get(k, "")
            text = self.escape(column.formatter.format(obj))
            width = len(text)
            if width > column.width:
                self.settings[k] = column._replace(width=width)
            results.append(text)
        return results

    # Setup before writing anything, setting column types and names

    def initialize_with(self, example_row: Row):
        r"""set up based on what is in the example row.

        This will assign formatters and initial widths to column settings
        It also determines the order in which cells occur on each row.
        """
        self.settings.clear()
        for k, obj in example_row.items():
            formatter = (
                Formatter(alignment="l") if obj is None else self.find_formatter(k, obj)
            )
            text = self.escape(formatter.format(obj))
            width = max(len(text), len(self.escape(k)))
            self.settings[k] = ColumnSettings(formatter, width)

    def find_formatter(self, name: str, obj: Any) -> Formatter:
        r"""the first formatter whose type matches ``obj``"""
        for potential_type, formatter in self.choices.items():
            if isinstance(obj, potential_type):
                return formatter
        raise ValueError(f"No formatter matched {obj} in column '{name}'.")

    # Assemble the components of the table

    def build_line(self, entries: Iterable[str]) -> str:
        r"""wrap and separate the entries with delimiters"""
        d = self.dialect.delimiter
        e = self.dialect.endchar
        p = self.dialect.padchar
        return (f"{e}{p}" + f"{p}{d}{p}".join(entries) + f"{p}{e}").strip()

    def _build_header(self) -> str:
        return self.build_line(
            self.justify_and_pad(col, self.escape(k))
            for k, col in self.settings.items()
        )

    def _build_horiz_rule(self) -> str:
        entries = (self.dialect.hrulechar * col.width for col in self.settings.values())
        d = self.dialect.delimiter
        e = self.dialect.endchar
        r = self.dialect.hrulechar
        return (f"{e}{r}" + f"{r}{d}{r}".join(entries) + f"{r}{e}").strip()

    def _build_body_line(self, cell_values: Iterable[str]) -> str:
        return self.build_line(
            self.justify_and_pad(col, val)
            for col, val in zip(self.settings.values(), cell_values)
        )

    # Purely text-related functions

    def justify_and_pad(self, col: ColumnSettings, text: str) -> str:
        r"""use column settings and global padding char to pad a cell"""
        return col.formatter.justify(text, col.width, self.dialect.padchar)

    def escape(self, text: str) -> str:
        r"""protect delimiters inside a cell"""
        d = self.dialect.delimiter
        return " ".join(text.replace(d, "\\" + d).splitlines())
