## Copyright (C) 2026 by Higher Expectations for Racine County
r"""custom data structures"""

from .validators import Validator


class ColumnSpec:
    r"""Describes a known column in a csv

    Attributes
    ----------
    name: str
        The verbatim header of the column
    validator: Validator
        Functor returning a score from 0.0 (invalid) to 1.0 (exact match)
    is_free_text: bool = False
        Prioritizes merging into this column on ties
    max_expected_len: int | None = None
    """

    def __init__(self, name: str, validator: Validator, is_free_text: bool = False, max_expected_len: int | None = None):
        self.name = name
        self.validator = validator
        self.is_free_text = is_free_text
        self.max_expected_len = max_expected_len

    def validate(self, text: str) -> float:
        r"""pass text to self.validator and return the result"""
        return self.validator(text)
