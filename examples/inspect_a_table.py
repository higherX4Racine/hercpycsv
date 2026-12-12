## Copyright (C) 2026 by Higher Expectations for Racine County
r"""an example, that spun out of control, of exporting parsed data."""

import argparse
from collections.abc import Mapping
from datetime import date

from typing import Any

from hercpycsv import (
    Dialect,
    Layout,
    Parser,
    IntColumn,
    TextColumn,
    DateColumn,
    BoolColumn,
)

type Row = Mapping[str, Any]


SECTION_SCHEMA = {
    "Section ID": IntColumn(),
    "Calendar ID": IntColumn(),
    "Course Number": TextColumn(max_len=32),
    "Teacher ID": IntColumn(),
    "Section Number": IntColumn(),
}

STAFF_SCHEMA = {
    "Person ID": IntColumn(),
    "Family Name": TextColumn(),
    "Given Name": TextColumn(),
    "Date of Birth": DateColumn(),
    "Sex": TextColumn(),
    "Black": BoolColumn(),
    "Latine": BoolColumn(),
    "Employee Number": TextColumn(max_len=7),
    "Email Address": TextColumn(),
    "Native American": BoolColumn(),
    "Asian": BoolColumn(),
    "Pacific Islander": BoolColumn(),
    "Multiracial": BoolColumn(),
    "White": BoolColumn(),
    "Start Date": DateColumn(),
    "End Date": DateColumn(),
}


def define_arguent_parser() -> argparse.ArgumentParser:
    r"""define the command line arguments for this script"""
    parser = argparse.ArgumentParser(description=r"Convert a csv into a Markdown table")
    parser.add_argument("input_path", help="The full path to the csv file.")
    parser.add_argument("output_path", help="The full path to the new table file.")
    return parser


def main():
    parser = define_arguent_parser()
    args = parser.parse_args()

    source_file = args.input_path

    if "section" not in source_file and "staff" not in source_file:
        raise ValueError(f"no schema available to read {source_file}")

    layout = Layout(SECTION_SCHEMA if "section" in source_file else STAFF_SCHEMA)

    parser = Parser(dialect=Dialect(), layout=layout)

    with open(source_file, "r", encoding="utf-8") as fh:
        lines = iter(fh)
        header = next(lines)
        rows = [*parser(lines)]

    print(header)
    print(rows)


if __name__ == "__main__":
    main()
