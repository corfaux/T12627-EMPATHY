"""End-to-end entry point used by the UI and by scripts/evaluate.py."""
from __future__ import annotations
from .m2_features.acoustic import analyse_audio
from .m3_fluency.fluency import analyse_fluency
from .m5_rules.indicator import decide


def run_analysis(audio_path: str, hr_path: str | None = None, calib_path: str | None = None,
                 thresholds: dict | None = None) -> dict:
    """Return {"m2":..., "m3":..., "result":...}. Nothing is shown before this returns (FR-1.5)."""
    m2 = analyse_audio(audio_path, hr_path=hr_path)
    m3 = analyse_fluency(audio_path)
    baseline = None
    if calib_path:
        from .m4_calibration.baseline import compute_baseline
        baseline = compute_baseline(calib_path)
    result = decide(m2, m3, thresholds=thresholds, baseline=baseline)
    return {"m2": m2, "m3": m3, "result": result}
