"""FR-2.7 to FR-2.9. Reads a per-presenter heart-rate CSV and summarises it over the recording.

Expected format (same columns as heart_rate_combined):
    timestamp, heart_rate_bpm [, motion_context, source, presenter]
Also accepted: the Watch export's own headers (Timestamp, Heart Rate (bpm), Motion Context), .csv or .xlsx.

Alignment (FR-2.7). The recording is assumed to start at:
  1. the `start` argument, if given;
  2. else the presenter's window start in config/presenter_windows.csv (if the file has a presenter column);
  3. else the file's first timestamp.
It ends at start + audio duration when the duration is known, otherwise at the window end / last reading.
Coverage is measured over that whole span, so sparse watch files are not over-credited.

Resting level (FR-2.8). Pass resting_bpm from M4 (FR-4.8) when known. Otherwise settings.rest_hr.method
decides: "first_minute" uses the mean of the first 60 s of the recording; anything else leaves it None.
The method used is reported as resting_method.

Quality (FR-2.9). heart_rate["quality"] is separate from the audio quality flag: poor heart-rate data
should drop the heart-rate cue, not make the whole analysis abstain. Readings outside
settings.heart_rate.plausible_bpm are excluded from the statistics and reported.
"""
from __future__ import annotations

import math

import pandas as pd

from ..config import load_presenter_windows, load_settings

_RENAME = {"Timestamp": "timestamp", "Heart Rate (bpm)": "bpm", "heart_rate_bpm": "bpm",
           "Motion Context": "motion_context"}
FIRST_MINUTE_S = 60


def load_hr_file(path: str) -> pd.DataFrame:
    """Return DataFrame[timestamp, bpm, (motion_context), (presenter)] sorted by time."""
    df = pd.read_excel(path) if str(path).lower().endswith((".xlsx", ".xls")) else pd.read_csv(path)
    df = df.rename(columns=_RENAME)
    missing = {"timestamp", "bpm"} - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns {sorted(missing)}; found {list(df.columns)}")
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["bpm"] = pd.to_numeric(df["bpm"], errors="coerce")
    df = df.dropna(subset=["timestamp", "bpm"])
    keep = [c for c in ("timestamp", "bpm", "motion_context", "presenter") if c in df.columns]
    return df[keep].sort_values("timestamp").reset_index(drop=True)


def _r(x, nd=1):
    return round(float(x), nd) if x is not None and math.isfinite(float(x)) else None


def hr_stats(df: pd.DataFrame, t0, t1, resting_bpm: float | None = None, bin_s: int = 5,
             plausible=(35, 220), min_coverage: float = 0.5, resting_method: str | None = None) -> dict:
    """Mean/max BPM inside [t0, t1], change from resting level, coverage and quality (FR-2.8, FR-2.9)."""
    t0, t1 = pd.Timestamp(t0), pd.Timestamp(t1)
    w = df[(df.timestamp >= t0) & (df.timestamp <= t1)]
    ok = w[(w.bpm >= plausible[0]) & (w.bpm <= plausible[1])]
    n_bad = len(w) - len(ok)

    n_bins = max(1, math.ceil((t1 - t0).total_seconds() / bin_s))
    covered = (ok.timestamp.sub(t0).dt.total_seconds().floordiv(bin_s).clip(upper=n_bins - 1).nunique()
               if len(ok) else 0)
    coverage = min(1.0, covered / n_bins)

    reasons = []
    if len(ok) == 0:
        reasons.append("no_readings")
    elif coverage < min_coverage:
        reasons.append("low_coverage")
    if n_bad:
        reasons.append("implausible_readings")

    mean = float(ok.bpm.mean()) if len(ok) else None
    return {
        "available": len(ok) > 0,
        "mean_bpm": _r(mean),
        "max_bpm": _r(ok.bpm.max()) if len(ok) else None,
        "resting_bpm": _r(resting_bpm),
        "resting_method": resting_method if resting_bpm is not None else None,
        "delta_from_rest_bpm": _r(mean - resting_bpm) if mean is not None and resting_bpm is not None else None,
        "n_readings": int(len(ok)),
        "coverage": round(coverage, 3),
        "implausible": bool(n_bad),
        "n_implausible": int(n_bad),
        "window": {"start": t0.isoformat(sep=" ", timespec="seconds"),
                   "end": t1.isoformat(sep=" ", timespec="seconds")},
        "quality": {"flag": bool(reasons), "reasons": reasons},
    }


def recording_window(df: pd.DataFrame, start=None, duration_s: float | None = None) -> tuple[pd.Timestamp, pd.Timestamp]:
    """(start, end) of the recording on the heart-rate clock. See module docstring."""
    window = None
    if "presenter" in df.columns and df["presenter"].nunique() == 1:
        try:
            window = load_presenter_windows().get(int(df["presenter"].iloc[0]))
        except (TypeError, ValueError):
            window = None
    if start is not None:
        t0 = pd.Timestamp(start)
    elif window:
        t0 = pd.Timestamp(window["start"])
    else:
        t0 = df.timestamp.min()
    if duration_s:
        t1 = t0 + pd.Timedelta(seconds=float(duration_s))
    elif window and start is None:
        t1 = pd.Timestamp(window["end"])
    else:
        t1 = df.timestamp.max()
    return t0, t1


def estimate_resting_bpm(df: pd.DataFrame, t0, method: str, plausible=(35, 220)) -> float | None:
    """Fallback resting level when M4 has not supplied one (FR-4.8)."""
    if method != "first_minute":
        return None
    t0 = pd.Timestamp(t0)
    w = df[(df.timestamp >= t0) & (df.timestamp < t0 + pd.Timedelta(seconds=FIRST_MINUTE_S))]
    w = w[(w.bpm >= plausible[0]) & (w.bpm <= plausible[1])]
    return float(w.bpm.mean()) if len(w) else None


def analyse_heart_rate_aligned(path: str, duration_s: float | None = None, resting_bpm: float | None = None,
                               start=None, settings: dict | None = None) -> tuple[dict, pd.DataFrame | None]:
    """Return (summary dict, DataFrame[offset_s, bpm] of plausible readings on the recording timeline)."""
    settings = settings or load_settings()
    hs = settings["heart_rate"]
    plausible = tuple(hs["plausible_bpm"])
    try:
        df = load_hr_file(path)
    except Exception as e:  # unreadable upload: drop the heart-rate cue, keep the analysis
        return ({"available": False, "error": str(e),
                 "quality": {"flag": True, "reasons": ["unreadable_file"]}}, None)
    if df.empty:
        return ({"available": False, "n_readings": 0, "coverage": 0.0,
                 "quality": {"flag": True, "reasons": ["no_readings"]}}, None)

    t0, t1 = recording_window(df, start=start, duration_s=duration_s)
    method = "provided"
    if resting_bpm is None:
        method = settings.get("rest_hr", {}).get("method")
        resting_bpm = estimate_resting_bpm(df, t0, method, plausible)
    out = hr_stats(df, t0, t1, resting_bpm=resting_bpm, bin_s=hs["bin_s"], plausible=plausible,
                   min_coverage=hs["min_coverage"], resting_method=method)

    w = df[(df.timestamp >= t0) & (df.timestamp <= t1) & df.bpm.between(*plausible)]
    aligned = pd.DataFrame({"offset_s": w.timestamp.sub(t0).dt.total_seconds().to_numpy(),
                            "bpm": w.bpm.to_numpy()})
    return out, aligned


def analyse_heart_rate(path: str, resting_bpm: float | None = None, duration_s: float | None = None,
                       start=None, settings: dict | None = None) -> dict:
    """Summarise a per-presenter file over the recording. resting_bpm comes from M4 (FR-4.8)."""
    return analyse_heart_rate_aligned(path, duration_s=duration_s, resting_bpm=resting_bpm,
                                      start=start, settings=settings)[0]
