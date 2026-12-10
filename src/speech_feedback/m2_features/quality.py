"""FR-2.5: set the quality flag when audio is too short, too quiet or too noisy to measure reliably.

A set flag tells M5 to abstain (FR-5.3), so only audio problems belong here.
Heart-rate problems get their own block inside m2["heart_rate"]["quality"] (FR-2.9).
"""
from __future__ import annotations
from ..contracts import Quality


def audio_quality(duration_s: float, rms_db: float, settings: dict,
                  snr_db: float | None = None, voiced_s: float | None = None) -> Quality:
    q = settings["quality"]
    reasons = []
    if duration_s < settings["audio"]["min_duration_s"]:
        reasons.append("too_short")
    if rms_db < q["min_rms_db"]:
        reasons.append("too_quiet")
    if snr_db is not None and snr_db < q.get("min_snr_db", float("-inf")):
        reasons.append("too_noisy")
    if voiced_s is not None and voiced_s < q.get("min_voiced_s", 0):
        reasons.append("too_little_voiced_speech")
    return {"flag": bool(reasons), "reasons": reasons}
