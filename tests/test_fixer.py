## Copyright (C) 2026 by Higher Expectations for Racine County
"""Tests that the Fixer runs its rules and validates every slice."""

from dataclasses import dataclass, field

import pytest

from hercpycsv import IntColumn, Layout, Parser, TextColumn
from hercpycsv.column import Column
from hercpycsv.fixer import Fixer, State


@dataclass
class SpyRule:
    r"""Records every (merged, column) it is asked to score and adds nothing."""

    calls: list[tuple[str, Column]] = field(default_factory=list)

    def __call__(self, merged: str, col: Column) -> float:
        self.calls.append((merged, col))
        return 0.0


@dataclass(frozen=True)
class FavorRule:
    r"""Adds a large bonus to one exact merged string."""

    favorite: str

    def __call__(self, merged: str, col: Column) -> float:
        return 10.0 if merged == self.favorite else 0.0


# ---- the Fixer runs its rules ---------------------------------------------------


def test_rules_are_called_for_text_and_strict_columns(standard_dialect):
    spy = SpyRule()
    text, number = TextColumn(is_free=True), IntColumn()

    Fixer(standard_dialect, [spy])([text, number], ["a", "b", "5"])

    assert ("a,b", text) in spy.calls
    assert ("5", number) in spy.calls


def test_rules_are_not_called_for_slices_that_fail_validation(standard_dialect):
    spy = SpyRule()
    number = IntColumn()

    Fixer(standard_dialect, [spy])([TextColumn(is_free=True), number], ["a", "b", "5"])

    assert all(col is not number or merged == "5" for merged, col in spy.calls)


def test_rules_given_as_a_generator_run_on_every_call(standard_dialect):
    spy = SpyRule()
    fixer = Fixer(standard_dialect, (rule for rule in [spy]))
    columns = [TextColumn(is_free=True), IntColumn()]

    fixer(columns, ["a", "b", "5"])
    first_run = len(spy.calls)
    fixer(columns, ["c", "d", "6"])

    assert first_run > 0
    assert len(spy.calls) == 2 * first_run


@pytest.mark.parametrize(
    ("favorite", "expected"),
    [
        ("a,b", ["a,b", "c"]),
        ("b,c", ["a", "b,c"]),
    ],
)
def test_a_rule_can_decide_between_otherwise_equal_splits(
    standard_dialect, favorite, expected
):
    columns = [TextColumn(is_free=True), TextColumn(is_free=True)]

    result = Fixer(standard_dialect, [FavorRule(favorite)])(columns, ["a", "b", "c"])

    assert result == expected


# ---- every slice is validated, including single tokens ------------------------------

TEXT_INT_TEXT = [TextColumn(is_free=True), IntColumn(), TextColumn(is_free=True)]

TEXT_INT_TEXT_CASES = [
    ("Hello, world,5,fine", ["Hello, world", "5", "fine"]),
    ("fine,5,Hello, world", ["fine", "5", "Hello, world"]),
    ("a, b, c,5,d", ["a, b, c", "5", "d"]),
    ("a, b,5,c, d", ["a, b", "5", "c, d"]),
]


@pytest.mark.parametrize(("line", "expected"), TEXT_INT_TEXT_CASES)
def test_type_validation_alone_keeps_words_out_of_an_int_column(
    standard_dialect, line, expected
):
    fixer = Fixer(standard_dialect, [])

    assert fixer(TEXT_INT_TEXT, line.split(",")) == expected


@pytest.mark.parametrize(("line", "expected"), TEXT_INT_TEXT_CASES)
def test_standard_rules_keep_words_out_of_an_int_column(
    standard_dialect, standard_rules, line, expected
):
    fixer = Fixer(standard_dialect, standard_rules)

    assert fixer(TEXT_INT_TEXT, line.split(",")) == expected


def test_parser_reads_text_int_text_rows(standard_dialect, standard_rules):
    layout = Layout(
        {"note": TEXT_INT_TEXT[0], "count": TEXT_INT_TEXT[1], "comment": TEXT_INT_TEXT[2]},
        has_header=False,
    )
    parser = Parser(standard_dialect, layout, *standard_rules)

    rows = [row for _, row in parser(["Hello, world,5,fine", "a, b, c,7,d"])]

    assert rows == [
        {"note": "Hello, world", "count": 5, "comment": "fine"},
        {"note": "a, b, c", "count": 7, "comment": "d"},
    ]


# ---- old tests, ported to the Fixer without stored state ---------------------------


def test_tie_together_joins_slices_and_normalizes_quotes(standard_dialect, standard_rules):
    fixer = Fixer(standard_dialect, standard_rules)
    tokens = ["10", "2026-12-08", '"part one', ' part two"', "OPEN", "99.50"]

    result = fixer._tie_together(State(1.1, [0, 1, 2, 4, 5, 6]), tokens)

    assert result == ["10", "2026-12-08", "part one, part two", "OPEN", "99.50"]


def test_raises_when_there_are_fewer_tokens_than_columns(standard_dialect):
    fixer = Fixer(standard_dialect, [])

    msg = r"No valid reconstruction for tokens: \['1', '2'\]"
    with pytest.raises(ValueError, match=msg):
        fixer([IntColumn(), IntColumn(), IntColumn()], ["1", "2"])
