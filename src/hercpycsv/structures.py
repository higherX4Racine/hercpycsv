## Copyright (C) 2026 by Higher Expectations for Racine County
r"""custom data structures"""

from typing import Callable


class ColumnSpec:
    r"""Describes a known column in a csv

    Attributes
    ----------
    name: str
        The verbatim header of the column
    validator: Callable[[str], float]
        Function returning a score from 0.0 (invalid) to 1.0 (exact match)
    is_free_text: bool = False
        Prioritizes merging into this column on ties
    """

    def __init__(
        self, name: str, validator: Callable[[str], float], is_free_text: bool = False
    ):
        self.name = name
        self.validator = validator
        self.is_free_text = is_free_text
