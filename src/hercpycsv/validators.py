## Copyright (C) 2026 by Higher Expectations for Racine County
r"""Cribbed from Google Gemini 4 Hydrogen"""

from datetime import datetime
import re
from typing import Callable

def is_int(val: str) -> float:
    return 1.0 if re.fullmatch(r"-?\d+", val.strip()) else 0.0


def is_float(val: str) -> float:
    return 1.0 if re.fullmatch(r"-?\d+(\.\d+)?", val.strip()) else 0.0


def is_iso_date(val: str) -> float:
    try:
        datetime.strptime(val.strip(), r"%Y-%m-%d")
        return 1.0
    except ValueError:
        return 0.0


def is_enum(allowed: set[str]) -> Callable[[str], float]:
    return lambda val: 1.0 if val.strip() in allowed else 0.0


def is_text(val: str) -> float:
    # Base score for generic text; slightly penalize if it still has dangling outer quotes
    if val.count('"') % 2 != 0:
        return 0.4
    return 0.6