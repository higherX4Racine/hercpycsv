## Copyright (C) 2026 by Higher Expectations for Racine County
"""Unit tests for Fixer using concrete Column and Validator classes."""

import pytest

from hercpycsv.fixer import Fixer, State


def test_initialize_states_dimensions_and_base_case():
    fixer = Fixer()
    fixer._reset_states()

    assert len(fixer.states) == 1
    assert fixer.states[(0, 0)] == State(0.0, [0])


def test_tie_together_joins_slices_and_normalizes_quotes():
    tokens = ["10", "2026-12-08", '"part one', ' part two"', "OPEN", "99.50"]
    splits = [0, 1, 2, 4, 5, 6]
    fixer = Fixer()
    fixer.best = State(1.1, splits)

    result = fixer._tie_together(tokens)

    assert result == [
        "10",
        "2026-12-08",
        "part one, part two",
        "OPEN",
        "99.50",
    ]


def test_tie_together_raises_on_empty_splits():
    tokens = ["10", "OPEN", "99.50"]
    splits = []
    fixer = Fixer()
    fixer.best = State(1.1, splits)

    msg = r"No valid reconstruction for tokens: \['10', 'OPEN', '99\.50'\]"
    with pytest.raises(ValueError, match=msg):
        fixer._tie_together(tokens)
