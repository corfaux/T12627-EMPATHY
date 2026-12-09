import json
import subprocess
import sys

import pytest
from speech_feedback.contracts import stub_m2, stub_m3
from speech_feedback.m5_rules.cues import build_cues, extract_values, flag_cue
from speech_feedback.m5_rules.feedback import select_feedback
from speech_feedback.m5_rules.indicator import decide
from speech_feedback.m5_rules.segments import is_sustained

TH = {"pitch_sd_hz": {"low": 20, "high": 60}, "intensity_sd_db": {"low": 3, "high": 9},
      "pause_ratio": {"low": .1, "high": .3}, "wpm": {"low": 100, "high": 160},
      "filler_per_min": {"low": 0, "high": 5}, "hr_delta_bpm": {"low": 0, "high": 15}}

BANK = [
    {"id": "pace_fast", "cue": "wpm", "status": "elevated", "text": "fast"},
    {"id": "filler_high", "cue": "filler_per_min", "status": "elevated", "text": "fillers"},
    {"id": "hr_up", "cue": "hr_delta_bpm", "status": "elevated", "text": "hr"},
    {"id": "insufficient", "cue": None, "status": "insufficient_evidence", "text": "not enough"},
]

def _inputs(pitch=25, intensity=6, pause=.2, wpm=150, filler=3.75, hr=None, hr_extra=None):
    """Stub M2/M3 results; defaults are all typical against TH. Override to flag a cue."""
    m2, m3 = stub_m2(), stub_m3()
    m2.pop("stub"), m3.pop("stub")
    m2["pitch"]["sd_hz"], m2["intensity_sd_db"], m2["pause"]["ratio"] = pitch, intensity, pause
    m3["wpm"], m3["filler_per_min"] = wpm, filler
    if hr is not None:
        m2["heart_rate"] = {"available": True, "coverage": .9, "delta_from_rest_bpm": hr, **(hr_extra or {})}
    return m2, m3

def _decide(m2, m3, **kw):
    return decide(m2, m3, thresholds=kw.pop("thresholds", TH), settings=kw.pop("settings", {}), **kw)

def test_single_spike_is_not_sustained():
    assert not is_sustained([50, 90, 50, 50], {"low": 0, "high": 60}, "elevated")

def test_two_consecutive_segments_are_sustained():
    assert is_sustained([50, 90, 95, 50], {"low": 0, "high": 60}, "elevated")

@pytest.mark.parametrize("value,expected", [(180, "elevated"), (130, "typical"), (80, "reduced")])
def test_flag_cue(value, expected):
    assert flag_cue(value, TH["wpm"]) == expected

def test_flag_cue_without_bounds_is_unavailable():
    assert flag_cue(150, None) is None and flag_cue(150, {"low": None, "high": 160}) is None

@pytest.mark.parametrize("extra", [{"available": False}, {"coverage": .1}, {"implausible": True}])
def test_unusable_heart_rate_is_not_a_cue(extra):
    m2, m3 = _inputs(hr=25, hr_extra=extra)
    assert "hr_delta_bpm" not in extract_values(m2, m3)

def test_baseline_beats_threshold_table():
    cues, _ = build_cues({"wpm": 180}, TH, baseline={"wpm": {"low": 150, "high": 200}})
    assert cues[0]["status"] == "typical" and cues[0]["reference"] == "user_baseline"

def test_cue_without_bounds_is_dropped():
    cues, _ = build_cues({"wpm": 180}, {})
    assert cues == []

def test_unsustained_spike_is_downgraded():
    segments = [{"wpm": v} for v in (150, 190, 150, 150)]
    cues, _ = build_cues({"wpm": 190}, TH, segments=segments)
    assert cues[0]["status"] == "typical"

def test_feedback_picks_furthest_cue_first_and_max_two():
    cues = [{"name": "wpm", "value": 165, "status": "elevated"},
            {"name": "filler_per_min", "value": 15, "status": "elevated"},
            {"name": "hr_delta_bpm", "value": 20, "status": "elevated"}]
    picks = select_feedback(cues, TH, bank=BANK)
    assert [p["id"] for p in picks] == ["filler_high", "hr_up"]

def test_feedback_falls_back_when_nothing_flagged():
    picks = select_feedback([{"name": "wpm", "value": 130, "status": "typical"}], TH, bank=BANK)
    assert picks == [{"id": "insufficient", "text": "not enough"}]

def test_feedback_falls_back_without_bank_entry():
    assert select_feedback([], TH, bank=[])[0]["id"] == "insufficient"

@pytest.mark.parametrize("kwargs,level", [
    (dict(pitch=10, wpm=180), "low"),
    (dict(pitch=10, wpm=180, filler=8), "moderate"),
    (dict(pitch=10, wpm=180, filler=8, intensity=12, hr=25), "high"),
])
def test_indicator_levels(kwargs, level):
    assert _decide(*_inputs(**kwargs))["indicator"] == level

def test_result_follows_contract():
    r = _decide(*_inputs(pitch=10, wpm=180, hr=25))
    assert r["module"] == "m5_rules" and "stub" not in r
    assert r["drivers"] == ["pitch_sd_hz", "wpm", "hr_delta_bpm"]
    assert 1 <= len(r["feedback"]) <= 2 and r["abstain_reason"] is None

def test_heart_rate_alone_cannot_decide():
    r = _decide(*_inputs(hr=25))
    assert r["indicator"] == "insufficient_evidence" and r["abstain_reason"] == "no_clear_pattern"

def test_one_flagged_cue_is_not_enough():
    assert _decide(*_inputs(wpm=180))["abstain_reason"] == "no_clear_pattern"

def test_abstain_when_too_short():
    m2, m3 = _inputs(pitch=10, wpm=180)
    m2["duration_s"] = 5
    assert _decide(m2, m3)["abstain_reason"] == "too_short"

def test_abstain_when_quality_flag_set():
    m2, m3 = _inputs(pitch=10, wpm=180)
    m3["quality"] = {"flag": True, "reasons": ["noisy"]}
    assert _decide(m2, m3)["abstain_reason"] == "quality_flag"

def test_abstain_when_transcript_confidence_low():
    m2, m3 = _inputs(pitch=10, wpm=180)
    m3["transcript_confidence"] = .2
    assert _decide(m2, m3)["abstain_reason"] == "low_transcript_confidence"

def test_abstain_when_too_few_cues():
    assert _decide(*_inputs(pitch=10, wpm=180), thresholds={})["abstain_reason"] == "too_few_cues"

def test_duration_limit_comes_from_audio_settings():
    m2, m3 = _inputs(pitch=10, wpm=180) # stub duration is 60 s
    r = _decide(m2, m3, settings={"audio": {"min_duration_s": 90}})
    assert r["abstain_reason"] == "too_short"

def test_level_cutoffs_come_from_rules_settings():
    r = _decide(*_inputs(pitch=10, wpm=180, filler=8), settings={"rules": {"moderate_at": 9, "high_at": 99}})
    assert r["indicator"] == "low"

def test_cli_prints_result_json(tmp_path):
    m2, m3 = _inputs(pitch=10, wpm=180, filler=8)
    files = {}
    for name, data in {"m2": m2, "m3": m3, "t": TH}.items():
        files[name] = tmp_path / f"{name}.json"
        files[name].write_text(json.dumps(data))
    out = subprocess.run([sys.executable, "-m", "speech_feedback.m5_rules.cli", str(files["m2"]), 
        str(files["m3"]), "--thresholds", str(files["t"])],
        capture_output=True, text=True, check=True).stdout
    assert json.loads(out)["indicator"] == "moderate"