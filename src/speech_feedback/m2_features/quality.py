"""FR-2.5: set quality flag when audio is too short, too quiet or too noisy."""
from ..contracts import Quality, ok_quality


def audio_quality(duration_s: float, rms_db: float, settings: dict) -> Quality:
    reasons = []
    if duration_s < settings["audio"]["min_duration_s"]:
        reasons.append("too_short")
    if rms_db < settings["quality"]["min_rms_db"]:
        reasons.append("too_quiet")
    # TODO: noise estimate
    q = ok_quality()
    q["reasons"], q["flag"] = reasons, bool(reasons)
    return q
