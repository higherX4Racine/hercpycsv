## Copyright (C) 2026 by Higher Expectations for Racine County

from dataclasses import FrozenInstanceError
from datetime import date

import pytest

from hercpycsv import Formatter
from hercpycsv.defaults import STANDARD_FORMATTERS

@pytest.mark.parametrize(
    "just,width,pad,should_be",
    [
        ("l", 8, " ", "foo     "),
        ("c", 8, " ", "  foo   "),
        ("r", 8, " ", "     foo"),
        ("l", 2, "-", "foo"),
        ("c", 2, "-", "foo"),
        ("r", 2, "-", "foo"),
    ],
)
def test_formatter_justify(just, width, pad, should_be):
    f = Formatter(alignment=just)
    if pad is not None:
        actually_is = f.justify("foo", width, pad)
    else:
        actually_is = f.justify("foo", width)
    assert actually_is == should_be


@pytest.mark.parametrize(
    "just,obj,should_be",
    [
        ("l", 3.14, "3.14"),
        ("c", 3.14, "3.14"),
        ("r", 3.14, "3.14"),
        ("l", -42, "-42"),
        ("c", -42, "-42"),
        ("r", -42, "-42"),
        ("l", "foo", "foo"),
        ("l", True, "True"),
        ("c", True, "True"),
        ("r", True, "True"),
        ("l", date(1999, 10, 31), "1999-10-31"),
        ("c", date(1999, 10, 31), "1999-10-31"),
        ("r", date(1999, 10, 31), "1999-10-31"),
    ],
)
def test_formatter_format(just, obj, should_be):
    f = Formatter(alignment=just)
    assert f.format(obj) == should_be


@pytest.mark.parametrize(
    "just,obj,width,pad,should_be",
    [
        ("l", 3.14, 12, None, "3.14        "),
        ("c", 3.14, 12, " ", "    3.14    "),
        ("r", 3.14, 12, " ", "        3.14"),
        ("l", -42, 12, " ", "-42         "),
        ("c", -42, 12, None, "    -42     "),
        ("r", -42, 12, " ", "         -42"),
        ("l", "foo", 12, "_", "foo_________"),
        ("c", "foo", 12, "_", "____foo_____"),
        ("r", "foo", 12, "_", "_________foo"),
        ("l", True, 12, " ", "True        "),
        ("c", True, 12, " ", "    True    "),
        ("r", True, 12, None, "        True"),
        ("l", date(1999, 10, 31), 12, " ", "1999-10-31  "),
        ("c", date(1999, 10, 31), 12, " ", " 1999-10-31 "),
        ("r", date(1999, 10, 31), 12, " ", "  1999-10-31"),
    ],
)
def test_formatter_call(just, obj, width,pad, should_be):
    f = Formatter(alignment=just)
    if pad is not None:
        actually_is = f(obj, width, pad)
    else:
        actually_is = f(obj, width)
    assert actually_is == should_be

# ---- Formatter details the writer relies on ---------------------------------------
# These test Formatter alone; they would also fit in test_formatter.py.


def test_unknown_alignment_means_left():
    """Intentional: any alignment other than "r" or "c" left-justifies."""
    assert Formatter(alignment="x")("ab", 5) == "ab   "  # type: ignore[arg-type]


def test_formatter_is_frozen():
    with pytest.raises(FrozenInstanceError):
        STANDARD_FORMATTERS[str].alignment = "r"  # type: ignore[misc]


def test_formatter_equality_follows_alignment():
    assert Formatter(alignment="r") == STANDARD_FORMATTERS[int]
    assert Formatter(alignment="r") != STANDARD_FORMATTERS[str]
    assert hash(Formatter(alignment="r")) == hash(STANDARD_FORMATTERS[int])


def test_formatter_is_keyword_only():
    with pytest.raises(TypeError):
        Formatter("l")  # type: ignore[misc]  # pylint: disable=missing-kwoa,too-many-function-args


def test_subclass_overrides_custom_format_only(slash_date):
    assert slash_date(alignment="r")(date(2026, 1, 2), 12) == "  01/02/2026"
