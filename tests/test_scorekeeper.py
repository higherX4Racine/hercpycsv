## Copyright (C) 2026 by Higher Expectations for Racine County
"""Unit tests for Scorekeeper and ScoringOptions."""

import pytest

from hercpycsv.dialect import Dialect
from hercpycsv.scorekeeper import Scorekeeper, ScoringOptions
from hercpycsv.structures import Column, TextFeatures
from hercpycsv.validators import ValidateInt, ValidateText


@pytest.fixture
def options() -> ScoringOptions:
    return ScoringOptions()


@pytest.fixture
def dialect() -> Dialect:
    return Dialect()


@pytest.fixture
def keeper(options: ScoringOptions, dialect: Dialect) -> Scorekeeper:
    return Scorekeeper(options=options, dialect=dialect)


# ---------------------------------------------------------------------------
# 1. Quote-boundary scoring
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw_merged", "expected_delta"),
    [
        ('"properly quoted"', 0.40),  # bounded_by_quotes
        ('  "padded quotes"  ', 0.40),  # outer whitespace stripped before check
        ('"unclosed quote', -0.40),  # unmatched_quotes (leading only)
        ('trailing quote"', -0.40),  # unmatched_quotes (trailing only)
        ('"', -0.40),  # single lone quote is unmatched (len < 2)
        ("unquoted text", 0.0),  # no outer quotes
    ],
)
def test_score_quote_boundaries(
    keeper: Scorekeeper, raw_merged: str, expected_delta: float
):
    col = Column(ValidateText(), TextFeatures(is_free_text=True))
    assert keeper.score_quote_boundaries(raw_merged, col) == pytest.approx(
        expected_delta
    )


# ---------------------------------------------------------------------------
# 2. Internal boundary scoring (multi-token merges)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tokens", "is_free_text", "expected_delta"),
    [
        # Single token -> no internal boundaries
        (["single"], False, 0.0),
        (["single"], True, 0.0),
        # Multiple tokens into a strict column -> flat penalty
        (["12", "34"], False, -0.60),
        (["a", "b", "c"], False, -0.60),
        # Multiple tokens into free text without special boundary cues -> base bonus
        (["part1", "part2"], True, 0.40),
        # Prose comma followed by space (", ") -> base (0.40) + comma_space (0.25)
        (["Hello", " world"], True, 0.65),
        # Merging across ``"Field A","Field B"`` -> base (0.40) + quote_delim_quote (-0.80)
        (['"Field A"', '"Field B"'], True, -0.40),
        # Both cues combined: ``"Field A", "Field B"`` -> 0.40 - 0.80 + 0.25
        (['"Field A"', ' "Field B"'], True, -0.15),
    ],
)
def test_score_internal_boundaries(
    keeper: Scorekeeper,
    tokens: list[str],
    is_free_text: bool,
    expected_delta: float,
):
    features = TextFeatures(is_free_text=is_free_text)
    assert keeper.score_internal_boundaries(tokens, features) == pytest.approx(
        expected_delta
    )


def test_comma_space_bonus_only_applies_to_comma_delimiter(options: ScoringOptions):
    pipe_keeper = Scorekeeper(
        options=options, dialect=Dialect(delimiter="|", quotechar="'")
    )
    features = TextFeatures(is_free_text=True)

    # Should only get absorb_extra_delimiters (0.40), not merge_when_comma_space
    assert pipe_keeper.score_internal_boundaries(["Hello", " world"], features) == (
        pytest.approx(options.absorb_extra_delimiters)
    )


# ---------------------------------------------------------------------------
# 3. Length-overflow scoring
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "max_len", "expected_delta"),
    [
        ("any length text", -1, 0.0),  # no limit configured
        ("exact", 5, 0.0),  # at exact limit
        ("short", 10, 0.0),  # below limit
        ("123456789012345", 10, -0.15),  # 50% overflow -> 0.5 * -0.30 = -0.15
        ("x" * 100, 10, -0.50),  # extreme overflow capped at -0.50
    ],
)
def test_score_length_of_text(
    keeper: Scorekeeper, text: str, max_len: int, expected_delta: float
):
    features = TextFeatures(max_expected_len=max_len)
    assert keeper.score_length_of_text(text, features) == pytest.approx(expected_delta)


# ---------------------------------------------------------------------------
# 4. Full __call__ orchestration
# ---------------------------------------------------------------------------


def test_empty_tokens_returns_empty_cell_score(
    keeper: Scorekeeper, options: ScoringOptions
):
    spec = Column("col", ValidateText())
    assert keeper([], spec) == pytest.approx(options.empty_cell_score)


def test_invalid_value_short_circuits(keeper: Scorekeeper):
    """A 0.0 validator score should immediately return 0.0 without heuristic bonuses."""
    spec = Column(ValidateInt(), text_features=None)
    # Even with valid outer quotes and prose comma-space, invalid types stay 0.0
    assert keeper(['"not_an_int', ' still_not"'], spec) == 0.0


def test_full_call_combines_all_heuristics(keeper: Scorekeeper):
    spec = Column(
        ValidateText(),
        TextFeatures(is_free_text=True, max_expected_len=50),
    )
    tokens = ['"Urgent: Server', ' DB down"']

    # Expected breakdown:
    #   base validator:        0.60
    #   bounded_by_quotes:    +0.40
    #   absorb_extra_delims:  +0.40
    #   merge_when_comma_sp:  +0.25
    #   length penalty:        0.00
    #   Total:                 1.65
    assert keeper(tokens, spec) == pytest.approx(1.65)
