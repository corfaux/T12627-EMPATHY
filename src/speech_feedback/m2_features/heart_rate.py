"""FR-2.7 to FR-2.9. Reads a per-presenter heart-rate CSV and summarises it.

Expected format (written by scripts/split_hr_by_presenter.py, same columns as heart_rate_combined):
    timestamp, heart_rate_bpm [, motion_context, source, presenter]
Also accepted: the Watch export's own headers (Timestamp, Heart Rate (bpm), Motion Context), .csv or .xlsx.
Each file is already cut to one presenter's recording window, so the file's first and last
timestamps ARE the recording timeline (FR-2.7).
"""
from __future__ import annotations
import pandas as pd

_RENAME = {"Timestamp": "timestamp", "Heart Rate (bpm)": "bpm", "heart_rate_bpm": "bpm",
           "Motion Context": "motion_context"}


def load_hr_file(path: str) -> pd.DataFrame:
    """Return DataFrame[timestamp, bpm, (motion_context)] sorted by time."""
    df = pd.read_excel(path) if str(path).lower().endswith((".xlsx", ".xls")) else pd.read_csv(path)
    df = df.rename(columns=_RENAME)
    missing = {"timestamp", "bpm"} - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns {sorted(missing)}; found {list(df.columns)}")
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["bpm"] = df["bpm"].astype(float)
    keep = [c for c in ("timestamp", "bpm", "motion_context") if c in df.columns]
    return df[keep].sort_values("timestamp").reset_index(drop=True)


def hr_stats(df: pd.DataFrame, t0, t1, resting_bpm: float | None = None,
             bin_s: int = 5, plausible=(35, 220)) -> dict:
    """Mean/max BPM inside [t0, t1], change from resting level, and coverage (FR-2.8, FR-2.9)."""
    t0, t1 = pd.Timestamp(t0), pd.Timestamp(t1)
    w = df[(df.timestamp >= t0) & (df.timestamp <= t1)]
    n_bins = max(1, int((t1 - t0).total_seconds() // bin_s))
    covered = w.timestamp.sub(t0).dt.total_seconds().floordiv(bin_s).nunique() if len(w) else 0
    coverage = min(1.0, covered / n_bins)
    implausible = bool(((w.bpm < plausible[0]) | (w.bpm > plausible[1])).any()) if len(w) else False
    out = {"available": len(w) > 0, "coverage": round(coverage, 3), "implausible": implausible,
           "resting_bpm": resting_bpm}
    if len(w):
        out.update(mean_bpm=float(w.bpm.mean()), max_bpm=float(w.bpm.max()))
        out["delta_from_rest_bpm"] = float(w.bpm.mean() - resting_bpm) if resting_bpm else None
    return out


def analyse_heart_rate(path: str, resting_bpm: float | None = None) -> dict:
    """Summarise a whole per-presenter file. resting_bpm comes from M4 (FR-4.8); None = no delta."""
    df = load_hr_file(path)
    if df.empty:
        return {"available": False}
    return hr_stats(df, df.timestamp.min(), df.timestamp.max(), resting_bpm=resting_bpm)
