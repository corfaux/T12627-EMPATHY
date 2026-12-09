"""FR-5.4, FR-5.5: pick 1-2 comments from config/feedback_bank.json, ranked by distance from threshold/baseline.

Bank entry: {"id", "cue", "status", "text"}
Fallback entry has "status": "insufficient_evidence" 
"""
from __future__ import annotations 
from ..config import load_feedback_bank

FALLBACK = {"id": "insufficient", "text": "There was not enough reliable evidence to say how nervous " "the delivery may have been."}

def _distance(cue: dict, bounds: dict) -> float: 
    lo, hi = bounds["low"], bounds["high"]
    span = (hi - lo) or 1.0 # normalized
    gap = cue["value"] - hi if cue["status"] == "elevated" else lo - cue["value"]
    return gap / span 

def select_feedback(cues: list[dict], bounds: dict | None = None, k: int = 2, bank: list[dict] | None = None) -> list[dict]:
    bank = bank if bank is not None else load_feedback_bank()
    k = max(1, min(k, 2))
    bounds = bounds or {}
    flagged = [c for c in cues if c["status"] != "typical" and c["name"] in bounds]
    flagged.sort(key=lambda c: _distance(c, bounds[c["name"]]), reverse=True)
    picks = []
    for c in flagged:
        e = next((b for b in bank if b["cue"] == c["name"] and b["status"] == c["status"]), None)
        if e:
            picks.append({"id": e["id"], "text": e["text"]})
        if len(picks) == k:
            break 
    if not picks: 
        e = next((b for b in bank if b["status"] == "insufficient_evidence"), FALLBACK)
        picks = [{"id": e["id"], "text": e["text"]}]
    return picks 