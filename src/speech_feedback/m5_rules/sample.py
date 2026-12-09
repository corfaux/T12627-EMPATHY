"""Synthetic M2/M3 outputs so M5 can be run and tested without the real modules."""

DEMO_THRESHOLDS = {
    "pitch_sd_hz":     {"low": 20,  "high": 50},
    "intensity_sd_db": {"low": 3,   "high": 8},
    "pause_ratio":     {"low": 0.1, "high": 0.35},
    "wpm":             {"low": 110, "high": 170},
    "filler_per_min":  {"low": 1,   "high": 6},
    "hr_delta_bpm":    {"low": 0,   "high": 20},
}

def _m2(pitch=35, inten=5, pause=0.2, hr=10, hr_ok=True,
        duration=45.0, flag=False, segments=None):
    return {
        "duration_s": duration,
        "quality": {"flag": flag},
        "pitch": {"sd_hz": pitch},
        "intensity_sd_db": inten,
        "pause": {"ratio": pause},
        "heart_rate": {"available": hr_ok, "coverage": 0.9 if hr_ok else 0.0,
                       "implausible": False, "delta_from_rest_bpm": hr},
        "segments": segments,
    }

def _m3(wpm=140, filler=3, conf=0.9, flag=False):
    return {"wpm": wpm, "filler_per_min": filler,
            "transcript_confidence": conf, "quality": {"flag": flag}}

# name -> (m2, m3); the expected indicator is noted for each
SCENARIOS = {
    "typical":       (_m2(), _m3()),                                      # no_clear_pattern
    "low":           (_m2(pitch=60, inten=10), _m3()),                    # 2 core -> low
    "moderate":      (_m2(pitch=60, inten=10, pause=0.5), _m3()),         # 3 core -> moderate
    "high":          (_m2(pitch=60, inten=10, pause=0.5, hr=30),
                      _m3(wpm=190, filler=9)),                            # 6 -> high
    "hr_only":       (_m2(hr=30), _m3()),                                 # HR alone -> abstain
    "hr_unusable":   (_m2(pitch=60, inten=10, hr_ok=False), _m3()),       # HR dropped, still works
    "too_short":     (_m2(duration=8), _m3()),                            # too_short
    "quality_flag":  (_m2(flag=True), _m3()),                             # quality_flag
    "low_conf":      (_m2(), _m3(conf=0.3)),                              # low_transcript_confidence
    "spike":         (_m2(pitch=60, segments=[{"pitch_sd_hz": v} for v in (60, 35, 34, 36)]),
                      _m3(wpm=190, filler=9)),                            # pitch spike dropped by FR-5.6
}

# Scenarios run by `cli --demo`: one that produces a level, one that abstains
DEMO_RUN = ("high", "too_short")