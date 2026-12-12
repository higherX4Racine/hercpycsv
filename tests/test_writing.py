## Copyright (C) 2026 by Higher Expectations for Racine County

from datetime import date
import re

import pytest

from hercpycsv import (
    DateColumn,
    Dialect,
    IntColumn,
    Layout,
    Parser,
    TextColumn,
)
from hercpycsv import TableWriter, OutputDialect
from hercpycsv.writing import ColumnSettings

@pytest.fixture(scope="module")
def csv_dialect() -> OutputDialect:
    return OutputDialect(
        endchar="", delimiter=",", hrulechar="", padchar=" ", newline="\n"
    )


@pytest.fixture(scope="module")
def markdown_dialect() -> OutputDialect:
    return OutputDialect(
        endchar="|", delimiter="|", hrulechar="-", padchar=" ", newline="\n"
    )


@pytest.fixture(scope="function")
def csv_writer(standard_formatters, csv_dialect) -> TableWriter:
    return TableWriter(choices=standard_formatters, dialect=csv_dialect)


@pytest.fixture(scope="function")
def markdown_writer(standard_formatters, markdown_dialect) -> TableWriter:
    return TableWriter(choices=standard_formatters, dialect=markdown_dialect)


def lines(table: str, newline: str = "\n") -> list[str]:
    """Split a table into lines, checking it ends with exactly one newline."""
    assert table.endswith(newline)
    return table[: -len(newline)].split(newline)


def test_dialect_validation():

    msg = "The delimiter must be a single character, not 'foo'."
    with pytest.raises(ValueError, match=re.escape(msg)):
        OutputDialect(delimiter="foo")

    msg = "The padchar must be a single character, not 'foo'."
    with pytest.raises(ValueError, match=re.escape(msg)):
        OutputDialect(padchar="foo")

    msg = "There must be 0 or 1 horizontal rule character(s), not 'foo'."
    with pytest.raises(ValueError, match=re.escape(msg)):
        OutputDialect(hrulechar="foo")

    od = OutputDialect()
    assert od.delimiter == "|"
    assert od.padchar == " "
    assert od.hrulechar == "-"
    assert od.endchar == "|"
    assert od.newline == "\n"


def test_escape(csv_writer, markdown_writer):
    assert csv_writer.escape(",") == "\\,"
    assert markdown_writer.escape(",") == ","

    assert csv_writer.escape("|") == "|"
    assert markdown_writer.escape("|") == "\\|"


@pytest.mark.parametrize(
    "text,should_be",
    [
        ("foo", "foo   "),
        ("3.14159", "3.14159"),
    ],
)
def test_justify_and_pad(
    text, should_be, standard_formatters, csv_writer, markdown_writer
):
    column = ColumnSettings(formatter=standard_formatters[bool], width=6)
    assert csv_writer.justify_and_pad(column, text) == should_be
    assert markdown_writer.justify_and_pad(column, text) == should_be


@pytest.mark.parametrize(
    "entries,should_be",
    ids=["vanilla", "with commas", "with pipes", "with quotes"],
    argvalues=[
        (["a", "b", "c"], {"csv": "a , b , c", "md": "| a | b | c |"}),
        (["a,", "b", "c"], {"csv": "a, , b , c", "md": "| a, | b | c |"}),
        (["a", "|b", "c"], {"csv": "a , |b , c", "md": "| a | |b | c |"}),
        (["a", "b", '"c"'], {"csv": 'a , b , "c"', "md": '| a | b | "c" |'}),
    ],
)
def test_build_line(entries, should_be, csv_writer, markdown_writer):
    assert csv_writer.build_line(entries) == should_be["csv"]
    assert markdown_writer.build_line(entries) == should_be["md"]


@pytest.mark.parametrize(
    "obj,typekey",
    [
        (False, bool),
        (date(2000, 1, 21), date),
        (-42, int),
        (3.14, float),
        ("hello, world", str),
    ],
)
def test_find_formatter(obj, typekey, standard_formatters):
    writer = TableWriter(choices=standard_formatters)
    assert writer.find_formatter("ignored", obj) == standard_formatters[typekey]


def test_no_formatter_match():
    writer = TableWriter(choices={})
    msg = "No formatter matched True in column 'foo'."
    with pytest.raises(ValueError, match=msg):
        writer.find_formatter("foo", True)


NUMBER_DATA = [
    dict(zip(("value", "name", "irr"), row))
    for row in [
        (3.14, "pi", True),
        (2.71828, "e", True),
        (42, "meaning", False),
        (0, "zero", False),
        (-1, "negative one", False),
    ]
]


@pytest.mark.parametrize(
    "row,should_be",
    ids=[x["name"] for x in NUMBER_DATA],
    argvalues=tuple(
        zip(
            NUMBER_DATA,
            [
                [(float, 5), (str, 4), (bool, 4)],
                [(float, 7), (str, 4), (bool, 4)],
                [(float, 5), (str, 7), (bool, 5)],
                [(float, 5), (str, 4), (bool, 5)],
                [(float, 5), (str, 12), (bool, 5)],
            ],
        )
    ),
)
def test_initialize_with(row, should_be, standard_formatters, markdown_writer):
    columns = dict(
        zip(
            row.keys(),
            [ColumnSettings(standard_formatters[t], w) for t, w in should_be],
        )
    )
    assert bool(markdown_writer.settings) is False
    markdown_writer.initialize_with(row)
    assert markdown_writer.settings["name"] == columns["name"]
    assert markdown_writer.settings["value"] == columns["value"]
    assert markdown_writer.settings["irr"] == columns["irr"]


CASES = tuple(
    zip(
        ["|", "|", "-", "%", ","],
        ["|", "o", "_", '"', ""],
        NUMBER_DATA,
    )
)


@pytest.mark.parametrize(
    "delim,end,row,should_be",
    ids=[x["name"] for x in NUMBER_DATA],
    argvalues=tuple(
        (*case, answer)
        for case, answer in zip(
            CASES,
            [
                ("| value | name | irr  |"),
                ("o   value | name | irr  o"),
                ("_ value - name    - irr   _"),
                (r'" value % name % irr   "'),
                ("value , name         , irr"),
            ],
        )
    ),
)
def test_build_header(standard_formatters, delim, end, row, should_be):
    dialect = OutputDialect(delimiter=delim, endchar=end)
    writer = TableWriter(choices=standard_formatters, dialect=dialect)
    writer.initialize_with(row)
    assert writer._build_header() == should_be


@pytest.mark.parametrize(
    "delim,hrule,row,should_be",
    ids=[x["name"] for x in NUMBER_DATA],
    argvalues=tuple(
        (*case, answer)
        for case, answer in zip(
            CASES,
            [
                ("|||||||||||||||||||||||"),
                ("|ooooooooo|oooooo|oooooo|"),
                ("|_______-_________-_______|"),
                (r'|"""""""%""""""%"""""""|'),
                ("|,,|"),
            ],
        )
    ),
)
def test_build_hrule(standard_formatters, delim, hrule, row, should_be):
    dialect = OutputDialect(delimiter=delim, hrulechar=hrule)
    writer = TableWriter(choices=standard_formatters, dialect=dialect)
    writer.initialize_with(row)
    assert writer._build_horiz_rule() == should_be


@pytest.mark.parametrize(
    "delim,end,row,should_be",
    ids=[x["name"] for x in NUMBER_DATA],
    argvalues=tuple(
        (*case, answer)
        for case, answer in zip(
            CASES,
            [
                ("|  3.14 | pi   | True |"),
                ("o 2.71828 | e    | True o"),
                ("_    42 - meaning - False _"),
                (r'"     0 % zero % False "'),
                ("-1 , negative one , False"),
            ],
        )
    ),
)
def test_build_body_line(standard_formatters, delim, end, row, should_be):
    dialect = OutputDialect(delimiter=delim, endchar=end)
    writer = TableWriter(choices=standard_formatters, dialect=dialect)
    writer.initialize_with(row)
    texts = []
    for k, column in writer.settings.items():
        obj = row.get(k, "")
        texts.append(writer.escape(column.formatter.format(obj)))
    assert writer._build_body_line(texts) == should_be


@pytest.mark.parametrize(
    "row,should_be",
    ids=[x["name"] for x in NUMBER_DATA],
    argvalues=tuple(
        zip(
            NUMBER_DATA,
            [
                ["3.14", "pi", "True"],
                ["2.71828", "e", "True"],
                ["42", "meaning", "False"],
                ["0", "zero", "False"],
                ["-1", "negative one", "False"],
            ],
        )
    ),
)
def test_first_row_touch(row, should_be, csv_writer, markdown_writer):
    csv_writer.initialize_with(row)
    markdown_writer.initialize_with(row)
    assert csv_writer.first_row_touch(row) == should_be
    assert markdown_writer.first_row_touch(row) == should_be


def test_first_pass_through(csv_writer, markdown_writer):
    should_be = [
        ["3.14", "pi", "True"],
        ["2.71828", "e", "True"],
        ["42", "meaning", "False"],
        ["0", "zero", "False"],
        ["-1", "negative one", "False"],
    ]
    csv_writer.initialize_with(NUMBER_DATA[0])
    markdown_writer.initialize_with(NUMBER_DATA[1])
    assert csv_writer.first_pass_through_rows(NUMBER_DATA) == should_be
    assert markdown_writer.first_pass_through_rows(NUMBER_DATA) == should_be


def test_building_a_table(csv_writer, markdown_writer):
    should_be = (
        "|   value | name         | irr   |\n"
        "|---------|--------------|-------|\n"
        "|    3.14 | pi           | True  |\n"
        "| 2.71828 | e            | True  |\n"
        "|      42 | meaning      | False |\n"
        "|       0 | zero         | False |\n"
        "|      -1 | negative one | False |\n"
    )
    assert markdown_writer(NUMBER_DATA) == should_be

    should_be = (
        "value , name         , irr\n"
        "3.14 , pi           , True\n"
        "2.71828 , e            , True\n"
        "42 , meaning      , False\n"
        "0 , zero         , False\n"
        "-1 , negative one , False\n"
    )

    assert csv_writer(NUMBER_DATA) == should_be


# ---- dialect characters not covered above -------------------------------------------


def test_build_line_with_a_non_space_padchar():
    writer = TableWriter(
        choices={}, dialect=OutputDialect(endchar="#", delimiter=";", padchar=".")
    )

    assert writer.build_line(["a", "b"]) == "#.a.;.b.#"


def test_custom_newline(standard_formatters):
    dialect = OutputDialect(hrulechar="=", newline="\r\n")
    table = TableWriter(choices=standard_formatters, dialect=dialect)([{"ab": 1}])

    assert lines(table, "\r\n") == ["| ab |", "|====|", "|  1 |"]


# ---- choosing formatters and columns ------------------------------------------------


def test_subclass_value_falls_back_to_its_base_type(standard_formatters):
    writer = TableWriter(choices={int: standard_formatters[int]})

    assert writer.find_formatter("flag", True) == standard_formatters[int]


def test_initialize_forgets_previous_columns(markdown_writer):
    markdown_writer.initialize_with({"a": 1, "b": 2})
    markdown_writer.initialize_with({"c": 3})

    assert list(markdown_writer.settings) == ["c"]


def test_writer_can_be_reused_for_another_table(markdown_writer):
    markdown_writer(NUMBER_DATA)

    assert lines(markdown_writer([{"c": 3}])) == ["| c |", "|---|", "| 3 |"]


def test_subclass_formatter_in_a_table(slash_date):
    writer = TableWriter(choices={date: slash_date(alignment="l")})

    assert lines(writer([{"d": date(2026, 1, 2)}]))[2] == "| 01/02/2026 |"


# ---- awkward input ----------------------------------------------------------------------


def test_rows_can_be_a_generator(markdown_writer):
    rows = ({"n": n} for n in range(3))

    assert lines(markdown_writer(rows))[2:] == ["| 0 |", "| 1 |", "| 2 |"]


@pytest.mark.parametrize(
    "rows",
    [pytest.param([], id="list"), pytest.param((r for r in []), id="generator")],
)
def test_no_rows_gives_just_a_newline(markdown_writer, rows):
    assert markdown_writer(rows) == "\n"


def test_cells_follow_keys_not_positions(markdown_writer):
    table = markdown_writer([{"a": 1, "b": "x"}, {"b": "yy", "a": 2}])

    assert lines(table)[3] == "| 2 | yy |"


def test_missing_key_renders_as_a_blank_cell(markdown_writer):
    assert lines(markdown_writer([{"a": 1, "b": "x"}, {"a": 2}]))[3] == "| 2 |   |"


def test_key_first_seen_in_a_later_row_gets_a_column(markdown_writer):
    assert lines(markdown_writer([{"a": 1}, {"a": 2, "b": 3}])) == [
        "| a | b |",
        "|---|---|",
        "| 1 |   |",
        "| 2 | 3 |",
    ]


def test_columns_keep_the_order_they_first_appear_in(markdown_writer):
    table = markdown_writer([{"a": None, "b": 1}, {"a": 2, "b": 3}])

    assert lines(table)[0] == "| a | b |"


def test_all_none_column_is_kept_and_left_aligned(markdown_writer):
    table = markdown_writer([{"a": 1, "end": None}, {"a": 2, "end": None}])

    assert lines(table) == [
        "| a | end |",
        "|---|-----|",
        "| 1 |     |",
        "| 2 |     |",
    ]


def test_none_renders_as_a_blank_cell(markdown_writer):
    assert lines(markdown_writer([{"n": 1}, {"n": None}]))[3] == "|   |"


def test_none_in_the_first_row_takes_a_later_formatter(markdown_writer):
    table = markdown_writer([{"n": None}, {"n": 42}])

    assert lines(table) == ["|  n |", "|----|", "|    |", "| 42 |"]


def test_none_is_blank_even_when_a_subclass_customizes_format(slash_date):
    writer = TableWriter(choices={date: slash_date(alignment="l")})

    assert lines(writer([{"d": date(2026, 1, 2)}, {"d": None}]))[3] == "|            |"


def test_delimiter_inside_a_column_name_is_escaped(markdown_writer):
    table = markdown_writer([{"a|b": 1}])

    assert lines(table) == [r"| a\|b |", "|------|", "|    1 |"]


def test_newline_inside_a_cell_stays_on_one_line(markdown_writer, csv_writer):
    assert lines(markdown_writer([{"note": "a\nb"}])) == [
        "| note |",
        "|------|",
        "| a b  |",
    ]
    assert csv_writer.escape("a\r\nb\nc") == "a b c"


# ---- with the Parser --------------------------------------------------------------------


def test_parser_output_makes_a_table(markdown_writer):
    layout = Layout(
        {"id": IntColumn(), "name": TextColumn(), "born": DateColumn(r"%Y-%m-%d")},
        has_header=False,
    )
    parser = Parser(Dialect(), layout)
    rows = [row for _, row in parser(["1,Lee, Jr.,2010-01-01", "22,Ann,"])]

    assert lines(markdown_writer(rows)) == [
        "| id | name     | born       |",
        "|----|----------|------------|",
        "|  1 | Lee, Jr. | 2010-01-01 |",
        "| 22 | Ann      |            |",
    ]
