from types import SimpleNamespace
import pytest
from speech_feedback.m3_fluency import fluency
from speech_feedback.m3_fluency.fluency import (
    analyse_fluency,
    count_fillers,
    load_fillers,
    words_per_minute,
)

def test_count_fillers():
    assert count_fillers("Um, I think, uh, we should, you know, go", ["um", "uh", "you know"]) == 3

def test_count_fillers_is_case_insensitive():
    assert count_fillers("UM, Uh... uM", ["um", "uh"]) == 3

def test_count_fillers_matches_whole_words_only():
    # "um" must not match inside "umbrella"/"humble", "like" not inside "likely"
    assert count_fillers("The umbrella is humble and likely fine", ["um", "like"]) == 0

def test_count_fillers_counts_repeats():
    assert count_fillers("um um um", ["um"]) == 3

def test_count_fillers_does_not_double_count_overlapping_phrases():
    fillers = ["ano", "kasi", "ano kasi", "so ayun"]
    assert count_fillers("ano kasi", fillers) == 1
    assert count_fillers("so ayun", fillers) == 1
    assert count_fillers("ano kasi, so ayun, ano", fillers) == 3

def test_count_fillers_empty_list_or_text():
    assert count_fillers("um uh", []) == 0
    assert count_fillers("", ["um"]) == 0

def test_wpm():
    assert words_per_minute(150, 60) == 150
    assert words_per_minute(10, 0) == 0

def test_wpm_fractional_and_negative_time():
    assert words_per_minute(30, 30) == 60
    assert words_per_minute(10, -5) == 0

def test_load_fillers_flattens_all_languages_lowercase(tmp_path):
    p = tmp_path / "fillers.yaml"
    p.write_text('en: ["Um", "You Know"]\nfil: ["Ano", " kasi "]\n', encoding="utf-8")
    assert load_fillers(p) == ["um", "you know", "ano", "kasi"]

def test_load_fillers_handles_empty_and_null_lists(tmp_path):
    p = tmp_path / "fillers.yaml"
    p.write_text("en: [um, uh]\nfil: []\nxx:\n", encoding="utf-8")
    assert load_fillers(p) == ["um", "uh"]

def test_load_fillers_empty_file(tmp_path):
    p = tmp_path / "fillers.yaml"
    p.write_text("", encoding="utf-8")
    assert load_fillers(p) == []

def test_load_fillers_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_fillers(tmp_path / "nope.yaml")

def _patch(monkeypatch, transcript, speech_s, total_s, confidence=0.8, language="en"):
    monkeypatch.setattr(
        fluency,
        "transcribe_with_speech_time",
        lambda path: (transcript, language, confidence, speech_s),
    )
    monkeypatch.setattr(fluency.sf, "info", lambda path: SimpleNamespace(duration=total_s))

def test_analyse_fluency_uses_speech_time(monkeypatch):
    # 8 words, 2 fillers, 30 s of speech inside a 60 s recording
    _patch(monkeypatch, "um one two three four five uh six", speech_s=30.0, total_s=60.0)
    r = analyse_fluency("a.wav", fillers=["um", "uh"])
    assert r["module"] == "m3_fluency"
    assert r["file"] == "a.wav"
    assert r["language"] == "en"
    assert r["transcript_confidence"] == 0.8
    assert r["speaking_time_s"] == 30.0
    assert r["wpm"] == 16.0          # 8 words / 0.5 min
    assert r["filler_count"] == 2
    assert r["filler_per_min"] == 4.0
    assert r["stub"] is False

def test_analyse_fluency_falls_back_to_total_duration(monkeypatch):
    _patch(monkeypatch, "um one two three", speech_s=0.0, total_s=60.0)
    r = analyse_fluency("a.wav", fillers=["um"])
    assert r["speaking_time_s"] == 60.0
    assert r["wpm"] == 4.0
    assert r["filler_per_min"] == 1.0

def test_analyse_fluency_zero_duration(monkeypatch):
    _patch(monkeypatch, "", speech_s=0.0, total_s=0.0)
    r = analyse_fluency("a.wav", fillers=["um"])
    assert r["wpm"] == 0.0
    assert r["filler_per_min"] == 0.0
    assert r["filler_count"] == 0

def test_analyse_fluency_loads_fillers_from_config(monkeypatch, tmp_path):
    p = tmp_path / "fillers.yaml"
    p.write_text("en: [um]\nfil: [ano kasi]\n", encoding="utf-8")
    monkeypatch.setattr(fluency, "FILLERS_PATH", p)
    _patch(monkeypatch, "um ano kasi go", speech_s=60.0, total_s=60.0)
    r = analyse_fluency("a.wav")
    assert r["filler_count"] == 2