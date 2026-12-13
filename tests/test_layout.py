## Copyright (C) 2026 by Higher Expectations for Racine County
"""Unit tests for finding a header and reordering the schema to match it."""

from datetime import date

import pytest

from hercpycsv import DateColumn, Dialect, IntColumn, Layout, Parser, TextColumn
from hercpycsv.defaults import build_standard_rules

SCHEMA = {"id": IntColumn(), "name": TextColumn(), "born": DateColumn(r"%Y-%m-%d")}


def numbered(*rows: str):
    """Number rows from 1 and split them on commas, like Parser.numbered_rows."""
    return iter([(num, row.split(",")) for num, row in enumerate(rows, start=1)])


@pytest.fixture
def layout() -> Layout:
    return Layout(SCHEMA)


# ---- match_header -------------------------------------------------------------------


def test_same_order_matches_unchanged(layout):
    assert layout.match_header(["id", "name", "born"]) == layout


def test_rearranged_names_reorder_the_schema(layout):
    matched = layout.match_header(["born", "id", "name"])

    assert list(matched.schema) == ["born", "id", "name"]
    assert matched.schema["id"] is SCHEMA["id"]


def test_match_keeps_the_other_settings():
    layout = Layout(SCHEMA, header_search=3)
    also_a_layout = layout.match_header(["name", "born", "id"])
    assert also_a_layout is not None
    assert also_a_layout.header_search == 3


def test_names_match_in_any_case_and_keep_the_schema_spelling(layout):
    matched = layout.match_header(["BORN", "Id", "nAmE"])

    assert list(matched.schema) == ["born", "id", "name"]


def test_mixed_case_keys_match_lower_case_names():
    layout = Layout({"Person ID": IntColumn(), "Name": TextColumn()})
    another_layout = layout.match_header(["name", "person id"])
    assert another_layout is not None
    assert list(another_layout.schema) == ["Name", "Person ID"]


def test_keys_that_differ_only_by_case_are_rejected_with_a_header():
    with pytest.raises(ValueError, match=r"more than case: \['ID', 'id'\]"):
        Layout({"id": IntColumn(), "ID": IntColumn(), "name": TextColumn()})


def test_keys_that_differ_only_by_case_are_allowed_without_a_header():
    layout = Layout({"id": IntColumn(), "ID": IntColumn()}, has_header=False)

    assert list(layout.schema) == ["id", "ID"]


def test_match_leaves_the_original_alone(layout):
    layout.match_header(["born", "id", "name"])

    assert list(layout.schema) == ["id", "name", "born"]


@pytest.mark.parametrize(
    "names",
    [
        pytest.param(["id", "name"], id="missing"),
        pytest.param(["id", "name", "born", "extra"], id="extra"),
        pytest.param(["id", "name", "nickname"], id="renamed"),
        pytest.param(["id", "id", "name"], id="duplicate"),
        pytest.param(["ID", "id", "name"], id="duplicate-by-case"),
        pytest.param([], id="empty"),
    ],
)
def test_anything_but_a_rearrangement_does_not_match(layout, names):
    assert layout.match_header(names) is None


# ---- find_header ----------------------------------------------------------------------


def test_no_header_returns_the_layout_and_consumes_nothing(standard_dialect):
    layout = Layout(SCHEMA, has_header=False)
    rows = numbered("1,Ann,2010-01-01")

    assert layout.find_header(rows, standard_dialect) is layout
    assert next(rows) == (1, ["1", "Ann", "2010-01-01"])


def test_header_is_consumed_and_data_is_left(layout, standard_dialect):
    rows = numbered("name,born,id", "Ann,2010-01-01,1")

    found = layout.find_header(rows, standard_dialect)

    assert list(found.schema) == ["name", "born", "id"]
    assert list(rows) == [(2, ["Ann", "2010-01-01", "1"])]


def test_quoted_and_padded_names_match(layout, standard_dialect):
    rows = numbered('"born", "id" ,name')

    assert list(layout.find_header(rows, standard_dialect).schema) == ["born", "id", "name"]


def test_search_skips_preamble_rows(standard_dialect):
    layout = Layout(SCHEMA, header_search=3)
    rows = numbered("Enrollment export", "run on,2026-12-11", "born,name,id", "2010-01-01,Ann,1")

    found = layout.find_header(rows, standard_dialect)

    assert list(found.schema) == ["born", "name", "id"]
    assert list(rows) == [(4, ["2010-01-01", "Ann", "1"])]


def test_search_stops_at_its_limit(standard_dialect):
    layout = Layout(SCHEMA, header_search=2)
    rows = numbered("Enrollment export", "run on,2026-12-11", "born,name,id")

    with pytest.raises(ValueError, match="first 2 non-blank"):
        layout.find_header(rows, standard_dialect)

    assert list(rows) == [(3, ["born", "name", "id"])]


def test_error_names_what_differs(layout, standard_dialect):
    rows = numbered("id,name,name,birthday")

    with pytest.raises(ValueError) as caught:
        layout.find_header(rows, standard_dialect)

    message = str(caught.value)
    assert "line 1" in message
    assert "missing: ['born']" in message
    assert "unexpected: ['birthday']" in message
    assert "duplicated: ['name']" in message


def test_error_ignores_case_too(layout, standard_dialect):
    rows = numbered("ID,Name,NAME,Birthday")

    with pytest.raises(ValueError) as caught:
        layout.find_header(rows, standard_dialect)

    message = str(caught.value)
    assert "missing: ['born']" in message
    assert "unexpected: ['Birthday']" in message
    assert "duplicated: ['NAME', 'Name']" in message


def test_empty_input_reports_the_end_of_file(layout, standard_dialect):
    with pytest.raises(ValueError, match="file ended"):
        layout.find_header(numbered(), standard_dialect)


@pytest.mark.parametrize("bad", [0, -1])
def test_header_search_must_be_positive(bad):
    with pytest.raises(ValueError, match="at least 1"):
        Layout(SCHEMA, header_search=bad)


# ---- through the Parser -----------------------------------------------------------------

@pytest.fixture()
def standard_parser(layout, standard_dialect):
    return Parser(standard_dialect, layout, *build_standard_rules(standard_dialect))

def test_parser_reads_columns_in_the_header_order(standard_parser):

    lines = ["born,id,name", "2010-01-01,1,Ann", "", "2011-02-03,2,Lee, Jr."]

    assert list(standard_parser(lines)) == [
        {"born": date(2010, 1, 1), "id": 1, "name": "Ann"},
        {"born": date(2011, 2, 3), "id": 2, "name": "Lee, Jr."},
    ]


def test_parser_skips_blank_lines_before_the_header(standard_parser):

    assert list(standard_parser(["", "name,born,id", "Ann,2010-01-01,1"])) == [
        {"name": "Ann", "born": date(2010, 1, 1), "id": 1},
    ]


def test_parser_can_read_files_in_different_orders(standard_parser):

    [first] = list(standard_parser(["name,id,born", "Ann,1,2010-01-01"]))
    [second] = list(standard_parser(["born,name,id", "2010-01-01,Ann,1"]))

    assert first == second


def test_parser_with_pipes_and_quoted_header(layout):
    pipe = Dialect(delimiter="|", quotechar="'")
    parser = Parser(pipe, layout, *build_standard_rules(pipe))

    assert list(parser(["'id'|'born'|'name'", "1|2010-01-01|Ann"])) == [
        {"id": 1, "born": date(2010, 1, 1), "name": "Ann"}
    ]


def test_parser_raises_when_the_header_is_wrong(standard_parser):

    with pytest.raises(ValueError, match="No header found"):
        list(standard_parser(["1,Ann,2010-01-01"]))
