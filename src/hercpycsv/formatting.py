## Copyright (C) 2026 by Higher Expectations for Racine County
r"""control the text representation of objects."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, final


@dataclass(frozen=True, kw_only=True)
class Formatter:
    r"""Create formatted strings from objects

    Attributes
    ----------
    alignment: Literal["l", "r", "c"]
        ``"r"`` for right, ``"c"`` for center, ``"l"`` or anything else is left
    """

    alignment: Literal["l", "r", "c"]
    _justify: Callable[..., str] = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        object.__setattr__(
            self,
            "_justify",
            {"l": str.ljust, "r": str.rjust, "c": str.center}.get(
                self.alignment, str.ljust
            ),
        )

    def _custom_format(self, obj: Any) -> str:
        r"""Override to handle fancy formatting"""
        return str(obj)

    @final
    def format(self, obj: Any) -> str:
        r"""Sanitize then format"""
        return self._custom_format(obj) if obj is not None else ""

    @final
    def justify(self, text: str, width: int, fillchar: str = " ") -> str:
        r"""I think this has to be declared because it wasn't working otherwise"""
        return self._justify(text, width, fillchar)

    @final
    def __call__(self, obj: Any, width: int, fillchar: str = " ") -> str:
        r"""shouldn't need overriding"""
        return self._justify(self.format(obj), width, fillchar)
