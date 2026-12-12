## Copyright (C) 2026 by Higher Expectations for Racine County
r"""custom data structures"""

from dataclasses import dataclass

from .column import Column

__all__ = [
    "Layout",
    "Schema",
]


type Schema = dict[str, Column]
r"""Schemas use keys, but with strict ordering, to track Columns."""


@dataclass(frozen=True)
class Layout:
    r"""which columns a csv has and whether there is a header

    Attributes
    ==========
    schema: Schema
        a dictionary of Column objects
    has_header: bool = True
        most csvs have headers but it's not universal.
    """

    schema: Schema
    has_header: bool = True
