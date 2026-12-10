"""FR-5.2, FR-5.3, FR-5.7.
Rules (from the draft):
  * Abstain if too short, a quality flag is set, transcript confidence below the limit, or < 2 cues available.
  * Give low/moderate/high only if >= 2 cues across groups are flagged, incl. >= 1 voice or fluency cue.
  * Heart rate can support a decision, never make it alone.
  * Level mapping: score = (# flagged voice/fluency cues) + (1 if any heart-rate cue flagged).
        score 2          -> low
        score 3          -> moderate   (settings: rules.moderate_at)
        score >= 4       -> high       (settings: rules.high_at)
    Max score is 6 (5 voice/fluency cues + HR). "elevated" and "reduced" both count as flagged.
"""
from __future__ import annotations
from ..config import load_settings, load_thresholds
from ..contracts import RulesResult, stub_rules
from .cues import extract_values, build_cues
from .feedback import select_feedback 

DEFAULTS = {
    "min_transcript_confidence": 0.6, 
    "min_cues_available": 2, 
    "min_hr_coverage": 0.5, 
    "moderate_at": 3, 
    "high_at": 5, 
    "sustained_run": 2
}

DEFAULT_MIN_DURATION_S = 20.0 

def _settings(settings: dict | None) -> dict: 
  # If there are settings, inject. Otherwise, read settings.yaml  
  if settings is not None: 
     return settings
  try:
     return load_settings()
  except FileNotFoundError: 
     return {}

def _rules(settings: dict) -> dict:
   r = {**DEFAULTS, **(settings.get("rules") or {})}
   r["min_duration_s"] = (settings.get("audio") or {}).get("min_duration_s", DEFAULT_MIN_DURATION_S)
   return r 

def _result(indicator, cues, drivers, bounds, reason=None) -> RulesResult: 
   return{
      "module": "m5_rules", "indicator": indicator, "cues": cues, "drivers": drivers, "feedback": select_feedback(cues, bounds) if indicator != "insufficient_evidence" else select_feedback([], bounds), "abstain_reason": reason
   }


def decide(m2: dict, m3: dict, thresholds: dict | None = None, baseline: dict | None = None, settings: dict | None = None) -> RulesResult:
    r = _rules(_settings(settings))
    if thresholds is None:
       try:
          thresholds = load_thresholds()
       except FileNotFoundError:
          thresholds = {} 
    values = extract_values(m2, m3, r["min_hr_coverage"])
    cues, bounds = build_cues(values, thresholds, baseline, m2.get("segments"), r["sustained_run"]) 

    # FR-5.3: abstain on bad or missing data
    reason = None 
    if (m2.get("duration_s") or 0) < r["min_duration_s"]:
       reason = "too_short"
    elif (m2.get("quality") or {}).get("flag") or (m3.get("quality") or {}).get("flag"):
       reason = "quality_flag"
    elif (m3.get("transcript_confidence") or 0) < r["min_transcript_confidence"]: 
       reason = "low_transcript_confidence"
    elif len(cues) < r["min_cues_available"]:
       reason = "too_few_cues"
    if reason:
       return _result("insufficient_evidence", cues, [], bounds, reason) 

    # FR-5.2: level only with >= 2 flagged cues included >= 1 acoustic/fluency cue
    flagged = [c for c in cues if c["status"] != "typical"]
    core = [c for c in flagged if c["group"] != "heart_rate"]
    hr = [c for c in flagged if c["group"] == "heart_rate"]
    if len(flagged) < 2 or not core: 
       return _result("insufficient_evidence", cues, [], bounds, "no_clear_pattern")

    score = len(core) + min(len(hr), 1)
    level = "high" if score >= r["high_at"] else "moderate" if score >= r["moderate_at"] else "low"
    return _result(level, cues, [c["name"] for c in flagged], bounds) # FR-5.7