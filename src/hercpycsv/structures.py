## Copyright (C) 2026 by Higher Expectations for Racine County
r"""custom data structures"""

from dataclasses import dataclass

from .validators import Validator

__all__ = [
    "Layout",
    "Column",
    "Schema",
]


@dataclass(frozen=True)
class TextFeatures:
    r"""Text columns can need more parameterization than numeric ones

    Attributes
    ----------
    is_free_text: bool = False
        Prioritizes merging into this column on ties
    max_expected_len: int = -1

    """

    is_free_text: bool = False
    max_expected_len: int = -1


@dataclass(frozen=True)
class Column:
    r"""Describes a known column in a csv

    Attributes
    ----------
    validator: Validator
        object that can coerce a string or quantify why not
    text_features: TextFeatures | None
    """

    validator: Validator
    text_features: TextFeatures | None = None


type Schema = dict[str, Column]
r"""Schemas use keys, but with strict ordering, to track Column specifications."""


@dataclass(frozen=True)
class Layout:
    r"""which columns a csv has and whether there is a header

    Attributes
    schema: Schema
        a dictionary of Column objects
    has_header: bool = True
        most csvs have headers but it's not universal.
    """
    schema: Schema
    has_header: bool = True
