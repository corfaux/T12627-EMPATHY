import pandas as pd
import pytest
from speech_feedback.m2_features.heart_rate import analyse_heart_rate, hr_stats, load_hr_file


def _write(tmp_path, bpm_col="heart_rate_bpm", n=60):
    ts = pd.date_range("2026-01-01 09:00:00", periods=n, freq="1s")
    p = tmp_path / "presenter_01.csv"
    pd.DataFrame({"timestamp": ts, bpm_col: [100] * n}).to_csv(p, index=False)
    return p


def test_load_presenter_csv(tmp_path):
    df = load_hr_file(str(_write(tmp_path)))
    assert list(df.columns) == ["timestamp", "bpm"] and len(df) == 60


def test_load_watch_style_headers(tmp_path):
    p = tmp_path / "w.csv"
    pd.DataFrame({"Timestamp": ["2026-01-01 09:00:00"], "Heart Rate (bpm)": [90], "Motion Context": [0]}).to_csv(p, index=False)
    assert load_hr_file(str(p)).bpm.iloc[0] == 90


def test_missing_columns_raise(tmp_path):
    p = tmp_path / "bad.csv"
    pd.DataFrame({"heart_rate": [1, 2]}).to_csv(p, index=False)
    with pytest.raises(ValueError):
        load_hr_file(str(p))


def test_hr_stats_delta_and_coverage(tmp_path):
    df = load_hr_file(str(_write(tmp_path)))
    s = hr_stats(df, df.timestamp.min(), df.timestamp.max(), resting_bpm=80)
    assert s["delta_from_rest_bpm"] == 20 and s["coverage"] == 1.0


def test_analyse_heart_rate_whole_file(tmp_path):
    assert analyse_heart_rate(str(_write(tmp_path)), resting_bpm=90)["delta_from_rest_bpm"] == 10


def _series(tmp_path, bpm, freq="1s", presenter=None, start="2026-01-01 09:00:00"):
    ts = pd.date_range(start, periods=len(bpm), freq=freq)
    df = pd.DataFrame({"timestamp": ts, "heart_rate_bpm": bpm})
    if presenter is not None:
        df.insert(0, "presenter", presenter)
    p = tmp_path / "hr.csv"
    df.to_csv(p, index=False)
    return str(p)


def test_first_minute_resting_fallback(tmp_path):
    s = analyse_heart_rate(_series(tmp_path, [80] * 60 + [110] * 60))
    assert s["resting_method"] == "first_minute" and s["resting_bpm"] == 80
    assert s["delta_from_rest_bpm"] == pytest.approx(15, abs=0.1)


def test_implausible_readings_excluded_and_flagged(tmp_path):
    s = analyse_heart_rate(_series(tmp_path, [100] * 59 + [300]), resting_bpm=90)
    assert s["implausible"] and s["n_implausible"] == 1
    assert s["max_bpm"] == 100 and s["delta_from_rest_bpm"] == 10
    assert "implausible_readings" in s["quality"]["reasons"]


def test_low_coverage_over_recording_duration(tmp_path):
    # 10 readings in the first 10 s of a 120 s recording
    s = analyse_heart_rate(_series(tmp_path, [100] * 10), duration_s=120)
    assert s["coverage"] < 0.5 and s["quality"]["reasons"] == ["low_coverage"]


def test_window_from_presenter_windows(tmp_path):
    # presenter 8's window starts 2026-11-20 09:39:00 in config/presenter_windows.csv;
    # readings start 2 minutes later, so the first-minute rest is unavailable and coverage is partial.
    p = _series(tmp_path, [100] * 360, presenter=8, start="2026-11-20 09:41:00")
    s = analyse_heart_rate(p)
    assert s["window"]["start"] == "2026-11-20 09:39:00"
    assert s["resting_bpm"] is None and s["delta_from_rest_bpm"] is None
    assert s["coverage"] == pytest.approx(0.75, abs=0.02)


def test_empty_file(tmp_path):
    p = tmp_path / "empty.csv"
    p.write_text("presenter,timestamp,heart_rate_bpm,motion_context,source\n")
    s = analyse_heart_rate(str(p))
    assert s["available"] is False and s["quality"]["reasons"] == ["no_readings"]


def test_unreadable_file_does_not_raise(tmp_path):
    p = tmp_path / "bad.csv"
    pd.DataFrame({"heart_rate": [1, 2]}).to_csv(p, index=False)
    s = analyse_heart_rate(str(p))
    assert s["available"] is False and s["quality"]["reasons"] == ["unreadable_file"]
