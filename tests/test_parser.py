## Copyright (C) 2026 by Higher Expectations for Racine County
"""Unit tests for Parser using concrete Column and Column classes."""

from datetime import date

import pytest

from hercpycsv import (
    Dialect,
    Parser,
    Layout,
    BoolColumn,
    DateColumn,
    EnumColumn,
    FloatColumn,
    IntColumn,
    TextColumn,
)


@pytest.fixture
def single_text_layout() -> Layout:
    return Layout(
        schema={
            "id": IntColumn(),
            "created_at": DateColumn(r"%Y-%m-%d"),
            "notes": TextColumn(),
            "status": EnumColumn("OPEN", "CLOSED", "PENDING"),
            "amount": FloatColumn(),
        }
    )


@pytest.fixture
def single_text_parser(single_text_layout, standard_dialect, standard_rules):
    return Parser(standard_dialect, single_text_layout, *standard_rules)


@pytest.fixture
def adjacent_text_layout() -> Layout:
    return Layout(
        schema={
            "id": IntColumn(),
            "subject": TextColumn(max_len=40),
            "description": TextColumn(),
            "active": BoolColumn(),
        }
    )


@pytest.fixture
def adjacent_text_parser(adjacent_text_layout, standard_dialect, standard_rules):
    return Parser(standard_dialect, adjacent_text_layout, *standard_rules)


# ---------------------------------------------------------------------------
# 2. Fast Path & Structural Error Handling
# ---------------------------------------------------------------------------


def test_parse_fast_path_and_blank_lines(single_text_parser):
    lines = [
        '101,2026-12-08,"Clean entry",OPEN,42.50',
        "",  # Blank line should be skipped without breaking line_num count
        '102,2026-12-09,"Second clean entry",CLOSED,10.00',
    ]

    parsed = list(single_text_parser(lines))
    assert parsed == [
        (
            1,
            {
                "id": 101,
                "created_at": date(2026, 12, 8),
                "notes": "Clean entry",
                "status": "OPEN",
                "amount": 42.50,
            },
        ),
        (
            3,
            {
                "id": 102,
                "created_at": date(2026, 12, 9),
                "notes": "Second clean entry",
                "status": "CLOSED",
                "amount": 10.00,
            },
        ),
    ]


def test_parse_raises_on_too_few_columns(
    single_text_parser,
):
    lines = ['101,2026-12-08,"Truncated line']

    with pytest.raises(ValueError, match="Line 1 has fewer columns"):
        list(single_text_parser(lines))


# ---------------------------------------------------------------------------
# 3. Row Reconstruction: Single & Adjacent Free-Text Columns
# ---------------------------------------------------------------------------


def test_reconstruct_single_free_text_with_unescaped_commas_and_quotes(
    single_text_parser,
):
    raw_line = '1042,2026-12-08,"Client said "call back, ASAP, please" re: invoice,PENDING,250.00'

    [(line_num, row)] = list(single_text_parser([raw_line]))
    assert line_num == 1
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

    [(line_num, row)] = list(adjacent_text_parser([raw_line]))
    assert line_num == 1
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

    [(_, row)] = list(adjacent_text_parser([raw_line]))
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

    [(_, row)] = list(parser([raw_line]))
    assert row["notes"] == "Pipe | inside | note"
    assert row["amount"] == 12.34
