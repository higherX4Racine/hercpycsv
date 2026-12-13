## Copyright (C) 2026 by Higher Expectations for Racine County
"""Unit tests for Parser using concrete Column and Column classes."""

from dataclasses import replace
from datetime import date

import pytest

from hercpycsv import (
    Dialect,
    Parser,
)

SINGLE_HEADER = "id,created_at,notes,status,amount"
ADJACENT_HEADER = "id,subject,description,active"


@pytest.fixture
def single_text_parser(single_text_layout, standard_dialect, standard_rules):
    return Parser(standard_dialect, single_text_layout, *standard_rules)


@pytest.fixture
def adjacent_text_parser(adjacent_text_layout, standard_dialect, standard_rules):
    return Parser(standard_dialect, adjacent_text_layout, *standard_rules)


def test_parser_needs_rules(single_text_layout, standard_dialect):
    with pytest.raises(ValueError, match="need some rules"):
        Parser(standard_dialect, single_text_layout)

# ---------------------------------------------------------------------------
# 2. Fast Path & Structural Error Handling
# ---------------------------------------------------------------------------


def test_parse_fast_path_and_blank_lines(single_text_parser):
    lines = [
        SINGLE_HEADER,
        '101,2026-12-08,"Clean entry",OPEN,42.50',
        "",  # Blank line should be skipped without breaking line_num count
        '102,2026-12-09,"Second clean entry",CLOSED,10.00',
    ]

    parsed = list(single_text_parser(lines))
    assert parsed == [
        {
            "id": 101,
            "created_at": date(2026, 12, 8),
            "notes": "Clean entry",
            "status": "OPEN",
            "amount": 42.50,
        },
        {
            "id": 102,
            "created_at": date(2026, 12, 9),
            "notes": "Second clean entry",
            "status": "CLOSED",
            "amount": 10.00,
        },
    ]


def test_parse_raises_on_too_few_columns(
    single_text_parser,
):
    lines = [SINGLE_HEADER, '101,2026-12-08,"Truncated line']

    with pytest.raises(ValueError, match="Line 2 has fewer columns"):
        list(single_text_parser(lines))


# ---------------------------------------------------------------------------
# 3. Row Reconstruction: Single & Adjacent Free-Text Columns
# ---------------------------------------------------------------------------


def test_reconstruct_single_free_text_with_unescaped_commas_and_quotes(
    single_text_parser,
):
    raw_line = '1042,2026-12-08,"Client said "call back, ASAP, please" re: invoice,PENDING,250.00'

    [row] = list(single_text_parser([SINGLE_HEADER, raw_line]))
    assert row == {
        "id": 1042,
        "created_at": date(2026, 12, 8),
        "notes": '"Client said "call back, ASAP, please" re: invoice',
        "status": "PENDING",
        "amount": 250.00,
    }


def test_reconstruct_two_adjacent_free_text_columns(
    adjacent_text_parser,
):
    raw_line = '77,"Urgent: Server, DB down","User reported "timeout, error 500" on login",true'

    [row] = list(adjacent_text_parser([ADJACENT_HEADER, raw_line]))
    assert row == {
        "id": 77,
        "subject": "Urgent: Server, DB down",
        "description": 'User reported "timeout, error 500" on login',
        "active": True,
    }


def test_length_cap_pushes_extra_tokens_into_second_text_column(adjacent_text_parser):
    """When quotes are missing,
    max_expected_len on ``subject`` steers overflow
    into ``description``."""
    # ``subject`` has max_expected_len=40; merging the long clause into ``subject`` exceeds 40 chars
    raw_line = (
        "88,Short title,"
        "Detailed explanation that is much longer than forty characters, "
        "with extra prose clauses,yes"
    )

    [row] = list(adjacent_text_parser([ADJACENT_HEADER, raw_line]))
    assert row["id"] == 88
    assert row["subject"] == "Short title"
    assert row["description"] == (
        "Detailed explanation that is much longer than forty characters, "
        "with extra prose clauses"
    )
    assert row["active"] is True


def test_custom_pipe_delimiter(single_text_layout, standard_rules):
    dialect = Dialect(delimiter="|", quotechar="'")
    parser = Parser(dialect, single_text_layout, *standard_rules)
    raw_line = "5|2026-12-08|'Pipe | inside | note'|OPEN|12.34"

    [row] = list(parser([SINGLE_HEADER.replace(",", "|"), raw_line]))
    assert row["notes"] == "Pipe | inside | note"
    assert row["amount"] == 12.34


def test_bad_value_reports_its_line(single_text_parser):
    lines = [
        SINGLE_HEADER,
        '101,2026-12-08,"ok",OPEN,1.0',
        '102,2026-12-08,"ok",NOPE,1.0',
    ]

    with pytest.raises(ValueError, match="'NOPE' not in") as caught:
        list(single_text_parser(lines))

    assert "while parsing line 3" in caught.value.__notes__

# ---------------------------------------------------------------------------
# 4. Headers
# ---------------------------------------------------------------------------


def test_without_a_header_columns_follow_the_layout(
    single_text_layout, standard_dialect, standard_rules
):
    layout = replace(single_text_layout, has_header=False)
    parser = Parser(standard_dialect, layout, *standard_rules)

    [row] = list(parser(['101,2026-12-08,"Clean entry",OPEN,42.50']))
    assert list(row) == list(single_text_layout.schema)
    assert row["notes"] == "Clean entry"


def test_header_case_does_not_matter_and_rows_use_the_schema_names(single_text_parser):
    lines = [
        "ID,Created_At,NOTES,Status,Amount",
        '101,2026-12-08,"Clean entry",OPEN,42.50',
    ]

    [row] = list(single_text_parser(lines))
    assert list(row) == ["id", "created_at", "notes", "status", "amount"]


def test_header_in_another_order_rearranges_the_columns(single_text_parser):
    lines = [
        "amount,status,notes,created_at,id",
        '42.50,OPEN,"Clean entry",2026-12-08,101',
    ]

    [row] = list(single_text_parser(lines))
    assert list(row) == ["amount", "status", "notes", "created_at", "id"]
    assert row == {
        "id": 101,
        "created_at": date(2026, 12, 8),
        "notes": "Clean entry",
        "status": "OPEN",
        "amount": 42.50,
    }


def test_repair_follows_the_header_order(adjacent_text_parser):
    lines = [
        "active,id,subject,description",
        'true,77,"Urgent: Server, DB down","User reported "timeout, error 500" on login"',
    ]

    [row] = list(adjacent_text_parser(lines))
    assert row == {
        "id": 77,
        "subject": "Urgent: Server, DB down",
        "description": 'User reported "timeout, error 500" on login',
        "active": True,
    }


def test_header_that_does_not_match_the_layout_raises(single_text_parser):
    lines = ["id,created,notes,status,amount", '101,2026-12-08,"Clean entry",OPEN,42.50']

    with pytest.raises(ValueError, match=r"missing: \['created_at'\]"):
        list(single_text_parser(lines))
