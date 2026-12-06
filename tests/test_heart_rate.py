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
