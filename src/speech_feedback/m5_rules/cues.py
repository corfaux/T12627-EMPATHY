"""FR-5.1: flag each cue typical / elevated / reduced against the threshold table or user baseline."""
from __future__ import annotations


def flag_cue(value: float, bounds: dict) -> str:
    low, high = bounds.get("low"), bounds.get("high")
    if low is None or high is None:
        return "typical"          # no usable threshold yet
    if value > high:
        return "elevated"
    if value < low:
        return "reduced"
    return "typical"
