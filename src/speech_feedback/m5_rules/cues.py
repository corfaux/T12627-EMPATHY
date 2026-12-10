"""FR-5.1: flag each cue typical / elevated / reduced against the threshold table or user baseline."""
from __future__ import annotations
from ..contracts import Cue
from .segments import is_sustained 

# cue name -> (group, path into the module result)
CUE_SPECS = {
    "pitch_sd_hz":      ("acoustic", "m2", ("pitch", "sd_hz")),
    "intensity_sd_db":  ("acoustic", "m2", ("intensity_sd_db",)),
    "pause_ratio":      ("acoustic", "m2", ("pause", "ratio")),
    "wpm":              ("fluency", "m3", ("wpm",)),
    "filler_per_min":   ("fluency", "m3", ("filler_per_min",)),
    "hr_delta_bpm":     ("heart_rate", "m2", ("heart_rate", "delta_from_rest_bpm")),
}

def _get(d: dict, path: tuple):
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return None
        d = d[p]
    return d

def extract_values(m2: dict, m3: dict, min_hr_coverage: float = 0.5) -> dict[str, float]:
    src = {"m2": m2, "m3": m3}
    out = {}
    hr = m2.get("heart_rate") or {}
    hr_ok = hr.get("available") and (hr.get("coverage") or 0) >= min_hr_coverage and not hr.get("implausible")
    for name, (group, mod, path) in CUE_SPECS.items():
        if group == "heart_rate" and not hr_ok: 
            continue # unusable heart rate (FR-2.9) 
        v = _get(src[mod], path)
        if v is not None:
            out[name] = float(v)
    return out 

def flag_cue(value: float, bounds: dict | None) -> str | None: 
    if not bounds or bounds.get("low") is None or bounds.get("high") is None:
        return None           # cue is unavailable, not 'typical'
    if value > bounds["high"]:
        return "elevated"
    if value < bounds["low"]:
        return "reduced"
    return "typical"

def build_cues(values: dict, thresholds: dict, baseline: dict | None = None, segments: list[dict] | None = None, min_run: int = 2):
    # Return (cues, bounds_used). Baseline beats the group threshold when it covers the cue. 
    cues: list[Cue] = []
    bounds_used: dict[str, dict] = {}
    for name, value in values.items():
        use_base = bool(baseline and baseline.get(name))
        bounds = baseline[name] if use_base else (thresholds or {}).get(name)
        status = flag_cue(value, bounds)
        if status is None:
            continue

        # FR-5.6: with enough segments, a flagged cue must persist, not be a single spike. 
        series = [s[name] for s in (segments or []) if s.get(name) is not None]
        if status != "typical" and len(series) >= 3 and not is_sustained(series, bounds, status, min_run): 
            status = "typical" 
        bounds_used[name] = bounds
        cues.append({
            "name": name, "group": CUE_SPECS[name][0], "value": value, "status": status, "reference": "user_baseline" if use_base else "threshold_table"
        })
    return cues, bounds_used