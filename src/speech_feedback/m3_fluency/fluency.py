"""FR-3.2, FR-3.3, FR-3.5."""
from __future__ import annotations
import re
from ..contracts import M3Result, stub_m3


def count_fillers(text: str, fillers: list[str]) -> int:
    t = text.lower()
    return sum(len(re.findall(rf"\b{re.escape(f.lower())}\b", t)) for f in fillers)


def words_per_minute(word_count: int, speaking_time_s: float) -> float:
    return word_count / (speaking_time_s / 60) if speaking_time_s > 0 else 0.0


def analyse_fluency(path: str) -> M3Result:
    """TODO(M3 owner): transcribe(path) -> compute wpm/fillers. Stub for now."""
    return stub_m3(path)
