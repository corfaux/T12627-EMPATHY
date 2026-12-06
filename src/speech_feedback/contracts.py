"""Shared JSON contract (Section 4). Plain dicts so everything is JSON-serialisable.

Every module returns a dict with a "module" key, a "quality" block and its features.
A stub sets "stub": True. Real implementations must not.
"""
from __future__ import annotations
from typing import Any, Optional, TypedDict

INDICATORS = ("low", "moderate", "high", "insufficient_evidence")
CUE_STATUS = ("typical", "elevated", "reduced")
CUE_GROUPS = ("acoustic", "fluency", "heart_rate")


class Quality(TypedDict):
    flag: bool                 # True = unreliable, M5 should not trust this module
    reasons: list[str]


class M2Result(TypedDict, total=False):
    module: str                # "m2_features"
    file: str
    duration_s: float
    voiced_ratio: float
    pitch: dict                # {"mean_hz": float, "sd_hz": float}
    intensity_sd_db: float
    pause: dict                # {"ratio": float, "count": int, "threshold_s": float}
    heart_rate: dict           # {"available": bool, "mean_bpm", "max_bpm", "resting_bpm",
                               #  "delta_from_rest_bpm", "coverage": float}
    segments: list[dict]       # optional per-segment values (FR-5.6)
    quality: Quality
    stub: bool


class M3Result(TypedDict, total=False):
    module: str                # "m3_fluency"
    file: str
    transcript: str
    language: str
    transcript_confidence: float
    speaking_time_s: float
    wpm: float
    filler_count: int
    filler_per_min: float
    quality: Quality
    stub: bool


class Cue(TypedDict):
    name: str                  # e.g. "wpm"
    group: str                 # one of CUE_GROUPS
    value: float
    status: str                # one of CUE_STATUS
    reference: str             # "threshold_table" or "user_baseline"


class RulesResult(TypedDict, total=False):
    module: str                # "m5_rules"
    indicator: str             # one of INDICATORS
    cues: list[Cue]
    drivers: list[str]         # which cues drove the decision (FR-5.7)
    feedback: list[dict]       # 1-2 {"id", "text"} from feedback_bank
    abstain_reason: Optional[str]
    stub: bool


def ok_quality() -> Quality:
    return {"flag": False, "reasons": []}


def stub_m2(path: str = "") -> M2Result:
    return {"module": "m2_features", "file": path, "duration_s": 60.0, "voiced_ratio": 0.7,
            "pitch": {"mean_hz": 180.0, "sd_hz": 25.0}, "intensity_sd_db": 6.0,
            "pause": {"ratio": 0.2, "count": 8, "threshold_s": 0.5},
            "heart_rate": {"available": False}, "quality": ok_quality(), "stub": True}


def stub_m3(path: str = "") -> M3Result:
    return {"module": "m3_fluency", "file": path, "transcript": "", "language": "en",
            "transcript_confidence": 0.9, "speaking_time_s": 48.0, "wpm": 150.0,
            "filler_count": 3, "filler_per_min": 3.75, "quality": ok_quality(), "stub": True}


def stub_rules() -> RulesResult:
    return {"module": "m5_rules", "indicator": "insufficient_evidence", "cues": [],
            "drivers": [], "feedback": [], "abstain_reason": "stub", "stub": True}
