## Copyright (C) 2026 by Higher Expectations for Racine County
"""Shared fixtures for the hercpycsv tests."""

import pytest


@pytest.fixture(autouse=True)
def fresh_date_cache():
    r"""Start and end every test with an empty date cache."""
    from hercpycsv.column import parse_date

    parse_date.cache_clear()
    yield
    parse_date.cache_clear()


@pytest.fixture(scope="module")
def standard_dialect():
    r"""basically the 'excel' dialect"""
    from hercpycsv import Dialect

    return Dialect()


@pytest.fixture(scope="module")
def standard_rules(standard_dialect):
    r"""The currently recommended settings for the repair heuristic."""
    from hercpycsv import build_standard_rules

    return build_standard_rules(standard_dialect)


@pytest.fixture(scope="module")
def single_text_schema():
    r"""A toy schema with these fields[and settings]:

    * id: int
    * created_at: date[ISO format]
    * notes: text[free, no max length]
    * status: enum[OPEN, CLOSED, PENDING]
    * amount: float
    """
    from hercpycsv import (
        IntColumn,
        DateColumn,
        TextColumn,
        EnumColumn,
        FloatColumn,
    )

    return {
        "id": IntColumn(),
        "created_at": DateColumn(r"%Y-%m-%d"),
        "notes": TextColumn(),
        "status": EnumColumn("OPEN", "CLOSED", "PENDING"),
        "amount": FloatColumn(),
    }


@pytest.fixture(scope="module")
def single_text_layout(single_text_schema):
    r"""Represents a csv with a header and the ``single_text_schema``"""
    from hercpycsv import Layout

    return Layout(schema=single_text_schema, has_header=True)


@pytest.fixture(scope="module")
def adjacent_text_schema():
    r"""A toy schema with these fields[and settings]:

    * id: int
    * subject: text[not free, max_len of 40]
    * description: text[free, no max length]
    * active: bool
    """
    from hercpycsv import (
        BoolColumn,
        IntColumn,
        TextColumn,
    )

    return {
        "id": IntColumn(),
        "subject": TextColumn(max_len=40),
        "description": TextColumn(),
        "active": BoolColumn(),
    }


@pytest.fixture(scope="module")
def adjacent_text_layout(adjacent_text_schema):
    r"""Represents a csv with a header and the ``adjacent_text_schema``"""
    from hercpycsv import Layout

    return Layout(schema=adjacent_text_schema, has_header=True)


@pytest.fixture(scope="module")
def standard_formatters():
    from datetime import date
    from hercpycsv import Formatter

    return {
        # must appear before int bc subclass
        bool: Formatter(alignment="l"),
        date: Formatter(alignment="l"),
        # must appear after bool bc superclass
        int: Formatter(alignment="r"),
        float: Formatter(alignment="r"),
        str: Formatter(alignment="l"),
    }


@pytest.fixture(scope="session")
def slash_date():
    r"""A Formatter subclass that writes dates as mm/dd/yyyy.

    Returns the class, so each test picks its own alignment:
    ``slash_date(alignment="l")``.
    """
    from dataclasses import dataclass

    from hercpycsv import Formatter

    @dataclass(frozen=True, kw_only=True)
    class SlashDate(Formatter):
        """A Formatter subclass that only overrides ``_custom_format``."""

        def _custom_format(self, obj):
            return obj.strftime("%m/%d/%Y")

    return SlashDate
