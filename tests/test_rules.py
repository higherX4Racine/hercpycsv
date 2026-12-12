## Copyright (C) 2026 by Higher Expectations for Racine County
"""Unit tests for the scoring rules and how the Fixer adds them up.

Rules receive the merged text after the Fixer has joined the tokens with the
delimiter and squished whitespace, so the cases below are already squished.
Each rule is built with its own made-up weights, so a test can tell which
branch a score came from; the standard weights are tested at the end.
"""

import dataclasses

import pytest

from hercpycsv import (
    CountQDQ,
    Dialect,
    IntColumn,
    PromoteAbsorbingDelimiters,
    PromoteProse,
    PunishLongText,
    RegexQDQ,
    ScoreQuotes,
    TextColumn,
)
from hercpycsv.fixer import Fixer
from hercpycsv.rules import PatternCounter, PatternFinder, RegexRule

REWARD = 0.5
PENALTY = -0.25
VALUE = -0.75

PIPE = Dialect(delimiter="|", quotechar="'")

FREE = TextColumn(is_free=True)
STRICT_TEXT = TextColumn()
NUMBER = IntColumn()


# ---------------------------------------------------------------------------
# 1. ScoreQuotes
# ---------------------------------------------------------------------------


@pytest.fixture
def score_quotes(standard_dialect) -> ScoreQuotes:
    return ScoreQuotes(dialect=standard_dialect, reward=REWARD, penalty=PENALTY)


@pytest.mark.parametrize(
    ("merged", "expected"),
    [
        pytest.param('"properly quoted"', REWARD, id="bounded"),
        pytest.param('""', REWARD, id="empty-quoted"),
        pytest.param('"unclosed quote', PENALTY, id="leading-only"),
        pytest.param('trailing quote"', PENALTY, id="trailing-only"),
        pytest.param('"', PENALTY, id="lone-quote"),
        pytest.param("unquoted text", 0.0, id="no-quotes"),
        pytest.param('a "quoted" word', 0.0, id="inner-quotes-only"),
    ],
)
def test_score_quotes_on_free_text(score_quotes, merged, expected):
    assert score_quotes(merged, FREE) == pytest.approx(expected)


def test_score_quotes_applies_to_every_text_column(score_quotes):
    assert score_quotes('"quoted"', STRICT_TEXT) == pytest.approx(REWARD)


def test_score_quotes_ignores_non_text_columns(score_quotes):
    assert score_quotes('"5', NUMBER) == 0.0


def test_score_quotes_expects_squished_text(score_quotes):
    # The Fixer strips outer whitespace before any rule runs.
    assert score_quotes('  "padded"  ', FREE) == 0.0


@pytest.mark.parametrize(
    ("merged", "expected"),
    [("'single'", REWARD), ('"double"', 0.0), ("'half", PENALTY)],
)
def test_score_quotes_uses_the_dialect_quotechar(merged, expected):
    rule = ScoreQuotes(dialect=PIPE, reward=REWARD, penalty=PENALTY)
    assert rule(merged, FREE) == pytest.approx(expected)


# ---------------------------------------------------------------------------
# 2. PromoteAbsorbingDelimiters
# ---------------------------------------------------------------------------


@pytest.fixture
def absorbing(standard_dialect) -> PromoteAbsorbingDelimiters:
    return PromoteAbsorbingDelimiters(
        dialect=standard_dialect, reward=REWARD, penalty=PENALTY
    )


@pytest.mark.parametrize(
    ("merged", "col", "expected"),
    [
        pytest.param("single", FREE, 0.0, id="no-merge-free"),
        pytest.param("12", NUMBER, 0.0, id="no-merge-int"),
        pytest.param("part1,part2", FREE, REWARD, id="merge-free"),
        pytest.param("a,b,c", FREE, REWARD, id="merge-free-once"),
        pytest.param("part1,part2", STRICT_TEXT, PENALTY, id="merge-strict-text"),
        pytest.param("12,34", NUMBER, PENALTY, id="merge-int"),
    ],
)
def test_promote_absorbing_delimiters(absorbing, merged, col, expected):
    assert absorbing(merged, col) == pytest.approx(expected)


@pytest.mark.parametrize(("merged", "expected"), [("a|b", REWARD), ("a,b", 0.0)])
def test_promote_absorbing_delimiters_uses_the_dialect_delimiter(merged, expected):
    rule = PromoteAbsorbingDelimiters(dialect=PIPE, reward=REWARD, penalty=PENALTY)
    assert rule(merged, FREE) == pytest.approx(expected)


# ---------------------------------------------------------------------------
# 3. Quote-delimiter-quote: CountQDQ and RegexQDQ
# ---------------------------------------------------------------------------

QDQ_RULES = [CountQDQ, RegexQDQ]


@pytest.mark.parametrize("rule_class", QDQ_RULES)
@pytest.mark.parametrize(
    ("merged", "matches"),
    [
        pytest.param('"Field A","Field B"', 1, id="one-join"),
        pytest.param('"A","B","C"', 2, id="two-joins"),
        pytest.param('"A",plain', 0, id="quote-on-one-side"),
        pytest.param("plain,text", 0, id="no-quotes"),
        pytest.param('"one field"', 0, id="no-delimiter"),
    ],
)
def test_qdq_rules_agree_on_exact_joins(standard_dialect, rule_class, merged, matches):
    rule = rule_class(dialect=standard_dialect, value=VALUE)
    assert rule(merged, FREE) == pytest.approx(VALUE * matches)


@pytest.mark.parametrize(
    ("merged", "count_matches", "regex_matches"),
    [
        pytest.param('"A" , "B"', 0, 1, id="whitespace-around-delimiter"),
        pytest.param('x",","y', 1, 2, id="lone-quote-token-overlaps"),
    ],
)
def test_qdq_rules_differ_on_whitespace_and_overlaps(
    standard_dialect, merged, count_matches, regex_matches
):
    count = CountQDQ(dialect=standard_dialect, value=VALUE)
    regex = RegexQDQ(dialect=standard_dialect, value=VALUE)
    assert count(merged, FREE) == pytest.approx(VALUE * count_matches)
    assert regex(merged, FREE) == pytest.approx(VALUE * regex_matches)


@pytest.mark.parametrize("rule_class", QDQ_RULES)
@pytest.mark.parametrize(
    ("merged", "matches"),
    [("'A'|'B'", 1), ('"A","B"', 0), ("plain|text", 0)],
)
def test_qdq_rules_use_the_dialect(rule_class, merged, matches):
    # "|" is a regex metacharacter, so this also checks that RegexQDQ escapes it.
    rule = rule_class(dialect=PIPE, value=VALUE)
    assert rule(merged, FREE) == pytest.approx(VALUE * matches)


# ---------------------------------------------------------------------------
# 4. PromoteProse
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("merged", "expected"),
    [
        pytest.param("Hello, world", VALUE, id="comma-space"),
        pytest.param("Hello, big, world", VALUE, id="counted-once"),
        pytest.param("Hello,world", 0.0, id="no-space"),
        pytest.param("Hello ,world", 0.0, id="space-before-only"),
        pytest.param("single", 0.0, id="no-delimiter"),
    ],
)
def test_promote_prose(standard_dialect, merged, expected):
    rule = PromoteProse(dialect=standard_dialect, value=VALUE)
    assert rule(merged, FREE) == pytest.approx(expected)


@pytest.mark.parametrize(("merged", "expected"), [("Hello| world", VALUE), ("Hello, world", 0.0)])
def test_promote_prose_uses_the_dialect_delimiter(merged, expected):
    rule = PromoteProse(dialect=PIPE, value=VALUE)
    assert rule(merged, FREE) == pytest.approx(expected)


# ---------------------------------------------------------------------------
# 5. PunishLongText
# ---------------------------------------------------------------------------


@pytest.fixture
def punish_long_text() -> PunishLongText:
    return PunishLongText(cap=-0.50, rate=-0.30)


@pytest.mark.parametrize(
    ("text", "max_len", "expected"),
    [
        pytest.param("any length text", -1, 0.0, id="no-limit"),
        pytest.param("any length text", 0, 0.0, id="zero-limit"),
        pytest.param("123456789", 10, 0.0, id="one-under-limit"),
        pytest.param("exact", 5, 0.0, id="at-limit"),
        pytest.param("short", 10, 0.0, id="below-limit"),
        pytest.param("123456789012345", 10, -0.15, id="half-over"),
        pytest.param("x" * 100, 10, -0.50, id="capped"),
    ],
)
def test_punish_long_text(punish_long_text, text, max_len, expected):
    col = TextColumn(is_free=True, max_len=max_len)
    assert punish_long_text(text, col) == pytest.approx(expected)


def test_punish_long_text_ignores_non_text_columns(punish_long_text):
    assert punish_long_text("1" * 100, NUMBER) == 0.0


# ---------------------------------------------------------------------------
# 6. What every rule shares
# ---------------------------------------------------------------------------


def test_regex_bases_are_abstract(standard_dialect):
    for base in (RegexRule, PatternCounter, PatternFinder):
        with pytest.raises(TypeError, match="abstract"):
            # pylint: disable-next=abstract-class-instantiated
            base(dialect=standard_dialect, value=VALUE) # pyright: ignore[reportAbstractUsage]


def test_rules_take_keyword_arguments_only(standard_dialect):
    with pytest.raises(TypeError):
        # pylint: disable-next=too-many-function-args,missing-kwoa
        RegexQDQ(standard_dialect, VALUE) # pyright: ignore[reportCallIssue]


def test_rules_are_frozen(standard_dialect):
    rule = PromoteProse(dialect=standard_dialect, value=VALUE)
    with pytest.raises(dataclasses.FrozenInstanceError):
        rule.value = 1.0  # type: ignore[misc]


def test_rules_compare_and_hash_by_value(standard_dialect):
    first = RegexQDQ(dialect=standard_dialect, value=VALUE)
    second = RegexQDQ(dialect=standard_dialect, value=VALUE)
    assert first == second
    assert len({first, second}) == 1
    assert first != RegexQDQ(dialect=PIPE, value=VALUE)


def test_compiled_pattern_stays_out_of_the_repr(standard_dialect):
    assert "_pattern" not in repr(RegexQDQ(dialect=standard_dialect, value=VALUE))


@pytest.mark.parametrize("col", [FREE, STRICT_TEXT, NUMBER], ids=["free", "strict", "int"])
@pytest.mark.parametrize("merged", ['"a","b"', "a, b", "12,34", "", '"'])
def test_standard_rules_handle_every_column_type(standard_rules, col, merged):
    for rule in standard_rules:
        assert isinstance(rule(merged, col), float)


# ---------------------------------------------------------------------------
# 7. The standard rules added up by Fixer.merge_score
# ---------------------------------------------------------------------------


@pytest.fixture
def standard_fixer(standard_dialect, standard_rules) -> Fixer:
    return Fixer(standard_dialect, standard_rules)


@pytest.mark.parametrize(
    ("tokens", "col", "expected"),
    [
        # 1.00 valid + 0.40 quotes + 0.40 absorb + 0.25 prose
        pytest.param(['"Urgent: Server', ' DB down"'], TextColumn(True, 50), 2.05, id="prose"),
        # 1.00 valid + 0.40 quotes + 0.40 absorb - 0.80 qdq
        pytest.param(['"Field A"', '"Field B"'], FREE, 1.00, id="qdq"),
        # CountQDQ misses the join because of the space: 1.00 + 0.40 + 0.40 + 0.25
        pytest.param(['"Field A"', ' "Field B"'], FREE, 2.05, id="qdq-with-space"),
        # 1.00 valid - 0.60 merge into strict column
        pytest.param(["part1", "part2"], STRICT_TEXT, 0.40, id="strict-text"),
        # 1.00 valid, nothing merged
        pytest.param(["42"], NUMBER, 1.00, id="single-int"),
        # 1.00 valid + 0.40 quotes
        pytest.param(['"one field"'], FREE, 1.40, id="single-quoted"),
    ],
)
def test_merge_score_adds_the_standard_rules(standard_fixer, tokens, col, expected):
    merged = standard_fixer.merge_and_squish(tokens)
    assert standard_fixer.merge_score(merged, col) == pytest.approx(expected)


@pytest.mark.parametrize(
    "tokens",
    [['"not_an_int', ' still_not"'], ["12", "34"], ["word"]],
)
def test_merge_score_skips_rules_when_validation_fails(standard_fixer, tokens):
    merged = standard_fixer.merge_and_squish(tokens)
    assert standard_fixer.merge_score(merged, NUMBER) == 0.0


def test_merge_and_squish_joins_and_collapses_whitespace(standard_fixer):
    assert standard_fixer.merge_and_squish(["  a ", "  b\t", " c  "]) == "a , b , c"
