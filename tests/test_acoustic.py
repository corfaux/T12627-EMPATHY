"""M2 voice features on synthetic audio (no participant data needed)."""
import json

import numpy as np
import pandas as pd
import parselmouth
import pytest

from speech_feedback.config import load_settings
from speech_feedback.m2_features.acoustic import analyse_audio, segment_bounds
from speech_feedback.m2_features.cli import main as cli_main

SR = 16000


def _voice(dur, f0=150.0, amp=0.3):
    """Harmonic-rich 'vowel' at f0 (Hz), so Praat's pitch tracker treats it as voiced."""
    t = np.arange(int(dur * SR)) / SR
    x = sum(np.sin(2 * np.pi * f0 * k * t) / k for k in range(1, 6))
    return amp * x / np.max(np.abs(x))


def _silence(dur):
    return np.zeros(int(dur * SR))


def _write(tmp_path, pieces, noise=1e-4, name="speech.wav", seed=0):
    x = np.concatenate(pieces)
    x = x + np.random.default_rng(seed).normal(0, noise, len(x))
    p = tmp_path / name
    parselmouth.Sound(x, sampling_frequency=SR).save(str(p), "WAV")
    return str(p)


@pytest.fixture
def speech(tmp_path):
    # 0.5 s lead-in silence, then 5 x (4 s voice + 1 s pause), last pause is trailing -> 4 internal pauses
    pieces = [_silence(0.5)]
    for _ in range(5):
        pieces += [_voice(4.0), _silence(1.0)]
    return _write(tmp_path, pieces)


def test_basic_features(speech):
    r = analyse_audio(speech)
    assert r["module"] == "m2_features" and "stub" not in r
    assert r["duration_s"] == pytest.approx(25.5, abs=0.05)
    assert r["pitch"]["mean_hz"] == pytest.approx(150, rel=0.03)
    assert r["pitch"]["sd_hz"] < 5                     # steady tone
    assert r["pause"]["count"] == 4                    # leading and trailing silence are not pauses
    assert r["pause"]["ratio"] == pytest.approx(4 / 25.5, abs=0.02)
    assert r["voiced_ratio"] == pytest.approx(20 / 25.5, abs=0.03)
    assert r["quality"] == {"flag": False, "reasons": []}
    assert r["heart_rate"] == {"available": False}
    json.dumps(r, allow_nan=False)


def test_short_pauses_below_threshold_are_ignored(tmp_path):
    pieces = []
    for _ in range(6):
        pieces += [_voice(3.5), _silence(0.3)]
    r = analyse_audio(_write(tmp_path, pieces))
    assert r["pause"]["count"] == 0


def test_pitch_variation_is_measured(tmp_path):
    flat = analyse_audio(_write(tmp_path, [_voice(10, 150), _voice(10, 150)], name="flat.wav"))
    varied = analyse_audio(_write(tmp_path, [_voice(10, 120), _voice(10, 200)], name="varied.wav"))
    assert varied["pitch"]["sd_hz"] > 30 > flat["pitch"]["sd_hz"]
    assert varied["pitch"]["sd_semitones"] > 3 > flat["pitch"]["sd_semitones"]


def test_quality_too_short(tmp_path):
    r = analyse_audio(_write(tmp_path, [_voice(5)]))
    assert r["quality"]["flag"] and "too_short" in r["quality"]["reasons"]


def test_quality_too_quiet(tmp_path):
    r = analyse_audio(_write(tmp_path, [_voice(25, amp=1e-4)], noise=1e-6))
    assert "too_quiet" in r["quality"]["reasons"]


def test_quality_too_noisy(tmp_path):
    r = analyse_audio(_write(tmp_path, [_voice(25, amp=0.05)], noise=0.1))
    assert "too_noisy" in r["quality"]["reasons"]


def test_quality_thresholds_come_from_settings(speech):
    s = load_settings()
    s["audio"]["min_duration_s"] = 60
    assert analyse_audio(speech, settings=s)["quality"]["reasons"] == ["too_short"]


def test_segments(speech):
    s = load_settings()
    s["segments"]["length_s"] = 12
    segs = analyse_audio(speech, settings=s)["segments"]
    assert [(g["start_s"], g["end_s"]) for g in segs] == [(0, 12), (12, 25.5)]   # 1.5 s tail merged
    assert {"pitch_mean_hz", "pitch_sd_hz", "intensity_sd_db", "pause_ratio"} <= set(segs[0])


def test_segment_bounds():
    assert segment_bounds(70, 30) == [(0, 30), (30, 70)]
    assert segment_bounds(80, 30) == [(0, 30), (30, 60), (60, 80)]
    assert segment_bounds(10, 30) == [(0, 10)]


def test_heart_rate_is_aligned_to_audio(speech, tmp_path):
    ts = pd.date_range("2026-01-01 09:00:00", periods=26, freq="1s")
    bpm = [80] * 10 + [100] * 16
    hr = tmp_path / "hr.csv"
    pd.DataFrame({"timestamp": ts, "heart_rate_bpm": bpm}).to_csv(hr, index=False)
    s = load_settings()
    s["segments"]["length_s"] = 10
    r = analyse_audio(speech, hr_path=str(hr), resting_bpm=70, settings=s)
    h = r["heart_rate"]
    assert h["available"] and h["resting_method"] == "provided"
    assert h["delta_from_rest_bpm"] == pytest.approx(np.mean(bpm) - 70, abs=0.1)
    assert [s["hr_mean_bpm"] for s in r["segments"]] == [80.0, 100.0, 100.0]


def test_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        analyse_audio("does_not_exist.wav")


def test_cli_prints_json(speech, capsys):
    cli_main([speech, "--no-segments"])
    out = json.loads(capsys.readouterr().out)
    assert out["module"] == "m2_features" and "segments" not in out
