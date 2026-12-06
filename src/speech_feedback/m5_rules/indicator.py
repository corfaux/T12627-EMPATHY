"""FR-5.2, FR-5.3, FR-5.7.
Rules (from the draft):
  * Abstain if too short, a quality flag is set, transcript confidence below the limit, or < 2 cues available.
  * Give low/moderate/high only if >= 2 cues across groups are flagged, incl. >= 1 voice or fluency cue.
  * Heart rate can support a decision, never make it alone.
TODO(M5 owner): the mapping from number of flagged cues to low/moderate/high is not yet defined - decide and document it.
"""
from __future__ import annotations
from ..contracts import RulesResult, stub_rules


def decide(m2: dict, m3: dict, thresholds: dict | None = None, baseline: dict | None = None) -> RulesResult:
    return stub_rules()
