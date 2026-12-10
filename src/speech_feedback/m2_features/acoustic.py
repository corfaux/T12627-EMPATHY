"""FR-2.1 to FR-2.6: voice features with Parselmouth, plus heart rate (FR-2.7 to FR-2.9).

analyse_audio(path) returns the M2 dict from contracts.py:
  * pitch        mean and SD of F0 over voiced frames (FR-2.1). Two-pass range: a wide first pass,
                 then floor = 0.75 * Q1 and ceiling = 1.5 * Q3 (De Looze & Hirst 2008), which avoids
                 octave jumps without assuming the speaker's sex. sd_semitones is the same spread on a
                 log scale, so low and high voices can be compared fairly.
  * intensity    SD of intensity (dB) over sounding frames only (FR-2.2), so pauses do not inflate it.
  * pause        internal silences of at least pause.threshold_s; ratio = pause time / duration (FR-2.3).
                 Leading and trailing silence is not a pause. A frame is silent when it is unvoiced AND
                 quieter than a threshold set from the file's own noise floor (config/settings.yaml, pause).
  * duration_s, voiced_ratio (sounding time / duration) (FR-2.4).
  * quality      too short, too quiet, too noisy, too little voiced speech (FR-2.5).
  * segments     the same features per settings.segments.length_s window (input to FR-5.6).
  * diagnostics  intermediate values for the M4 audit (noise floor, SNR, thresholds used).

Any format Praat reads works (WAV, MP3, FLAC, ...). Video must go through M4 preprocessing first.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import parselmouth

from ..config import load_settings
from ..contracts import M2Result
from .quality import audio_quality


# ---------------------------------------------------------------- loading

def load_sound(path: str) -> parselmouth.Sound:
    """Read an audio file as a mono Parselmouth Sound."""
    if not Path(path).is_file():
        raise FileNotFoundError(path)
    try:
        snd = parselmouth.Sound(str(path))
    except parselmouth.PraatError as e:
        raise ValueError(f"Could not read audio from {path}; convert it to WAV first "
                         f"(m4_calibration.preprocess.to_standard_wav). Praat: {e}") from e
    return snd.convert_to_mono() if snd.n_channels > 1 else snd


# ---------------------------------------------------------------- helpers

def _num(x, nd: int = 3):
    """Round for JSON; NaN/inf become None."""
    if x is None:
        return None
    x = float(x)
    return round(x, nd) if math.isfinite(x) else None


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """[start, end) index pairs of consecutive True values."""
    if not mask.any():
        return []
    d = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def _sd(x: np.ndarray):
    return float(np.std(x, ddof=1)) if len(x) >= 2 else None


# ---------------------------------------------------------------- pitch (FR-2.1)

def pitch_track(snd: parselmouth.Sound, ps: dict) -> tuple[np.ndarray, np.ndarray, tuple[float, float]]:
    """Return (frame times, F0 in Hz with NaN for unvoiced frames, (floor, ceiling) used)."""
    def run(floor, ceiling):
        p = snd.to_pitch_ac(time_step=ps["time_step_s"], pitch_floor=floor, pitch_ceiling=ceiling)
        f0 = p.selected_array["frequency"]
        return p.xs(), np.where(f0 > 0, f0, np.nan)

    floor, ceiling = float(ps["floor_hz"]), float(ps["ceiling_hz"])
    t, f0 = run(floor, ceiling)
    voiced = f0[~np.isnan(f0)]
    if len(voiced) >= 20:   # enough voicing to estimate the speaker's own range
        q1, q3 = np.percentile(voiced, [25, 75])
        floor = max(30.0, ps["floor_factor"] * q1)
        ceiling = max(floor + 50.0, ps["ceiling_factor"] * q3)
        t, f0 = run(floor, ceiling)
    return t, f0, (floor, ceiling)


def pitch_summary(f0: np.ndarray) -> dict:
    v = f0[~np.isnan(f0)]
    if len(v) < 2:
        return {"mean_hz": None, "sd_hz": None, "sd_semitones": None}
    st = 12 * np.log2(v / np.median(v))
    return {"mean_hz": _num(v.mean(), 2), "sd_hz": _num(_sd(v), 2), "sd_semitones": _num(_sd(st), 3)}


# ---------------------------------------------------------------- pauses (FR-2.3, FR-2.4)

def silence_threshold_db(intensity_db: np.ndarray, pp: dict) -> tuple[float, float, float]:
    """(threshold, noise floor, speech level) in dB for this file."""
    floor, speech = np.percentile(intensity_db, [pp["noise_percentile"], pp["speech_percentile"]])
    return float(floor + pp["threshold_fraction"] * (speech - floor)), float(floor), float(speech)


def sounding_mask(intensity_db: np.ndarray, threshold_db: float, dt: float, min_sounding_s: float,
                  voiced: np.ndarray | None = None) -> np.ndarray:
    """True where the frame is speech: loud enough, or voiced (soft speech is still speech).
    Short sounding bursts (clicks, bumps) count as silence."""
    mask = intensity_db >= threshold_db
    if voiced is not None:
        mask |= voiced
    min_frames = max(1, int(round(min_sounding_s / dt)))
    for a, b in _runs(mask):
        if b - a < min_frames:
            mask[a:b] = False
    return mask


def find_pauses(mask: np.ndarray, times: np.ndarray, dt: float, min_pause_s: float) -> list[tuple[float, float]]:
    """Silent intervals of at least min_pause_s between the first and last sounding frame, in seconds."""
    sounding = np.flatnonzero(mask)
    if len(sounding) == 0:
        return []
    first, last = sounding[0], sounding[-1]
    pauses = []
    for a, b in _runs(~mask[first:last + 1]):
        a, b = a + first, b + first
        if (b - a) * dt >= min_pause_s:
            pauses.append((float(times[a] - dt / 2), float(times[b - 1] + dt / 2)))
    return pauses


def _overlap(intervals, s: float, e: float) -> float:
    return sum(max(0.0, min(b, e) - max(a, s)) for a, b in intervals)


# ---------------------------------------------------------------- segments (for FR-5.6)

def segment_bounds(duration_s: float, length_s: float) -> list[tuple[float, float]]:
    """Consecutive windows; a final piece shorter than half a window joins the previous one."""
    if length_s <= 0 or duration_s <= 0:
        return [(0.0, duration_s)]
    edges = list(np.arange(0.0, duration_s, length_s)) + [duration_s]
    bounds = [(float(a), float(b)) for a, b in zip(edges[:-1], edges[1:])]
    if len(bounds) > 1 and bounds[-1][1] - bounds[-1][0] < length_s / 2:
        bounds[-2] = (bounds[-2][0], bounds[-1][1])
        bounds.pop()
    return bounds


def segment_features(bounds, pitch_t, f0, int_t, int_db, mask, pauses) -> list[dict]:
    out = []
    for s, e in bounds:
        f = f0[(pitch_t >= s) & (pitch_t < e)]
        f = f[~np.isnan(f)]
        sel = (int_t >= s) & (int_t < e)
        loud = int_db[sel & mask]
        out.append({
            "start_s": _num(s, 2), "end_s": _num(e, 2),
            "pitch_mean_hz": _num(f.mean(), 2) if len(f) else None,
            "pitch_sd_hz": _num(_sd(f), 2),
            "intensity_sd_db": _num(_sd(loud), 3),
            "pause_ratio": _num(_overlap(pauses, s, e) / (e - s), 3) if e > s else None,
        })
    return out


# ---------------------------------------------------------------- entry point (FR-2.6)

def analyse_audio(path: str, hr_path: str | None = None, resting_bpm: float | None = None,
                  settings: dict | None = None) -> M2Result:
    """Voice features for one recording, plus heart-rate features when hr_path is given."""
    settings = settings or load_settings()
    ps, pp = settings["pitch"], settings["pause"]

    snd = load_sound(path)
    duration = float(snd.duration)
    samples = snd.values[0]
    rms = float(np.sqrt(np.mean(samples ** 2))) if samples.size else 0.0
    rms_dbfs = 20 * math.log10(rms) if rms > 0 else -math.inf

    pitch_t, f0, (p_floor, p_ceiling) = pitch_track(snd, ps)
    voiced_s = float(np.count_nonzero(~np.isnan(f0)) * ps["time_step_s"])

    intensity = snd.to_intensity(minimum_pitch=ps["floor_hz"], time_step=ps["time_step_s"])
    int_t, int_db = intensity.xs(), intensity.values[0]
    dt = float(intensity.time_step)
    if len(int_db) == 0:      # sound shorter than one analysis window
        thr = noise = speech = math.nan
        mask, pauses = np.zeros(0, bool), []
    else:
        thr, noise, speech = silence_threshold_db(int_db, pp)
        voiced = np.interp(int_t, pitch_t, (~np.isnan(f0)).astype(float)) > 0.5 if len(pitch_t) else None
        mask = sounding_mask(int_db, thr, dt, pp["min_sounding_s"], voiced=voiced)
        pauses = find_pauses(mask, int_t, dt, pp["threshold_s"])
    pause_s = sum(b - a for a, b in pauses)
    snr = speech - noise

    segments = segment_features(segment_bounds(duration, settings["segments"]["length_s"]),
                                pitch_t, f0, int_t, int_db, mask, pauses)

    result: M2Result = {
        "module": "m2_features",
        "file": str(path),
        "duration_s": _num(duration, 2),
        "voiced_ratio": _num(np.count_nonzero(mask) * dt / duration, 3) if duration > 0 else None,
        "pitch": pitch_summary(f0),
        "intensity_sd_db": _num(_sd(int_db[mask]), 3),
        "pause": {"ratio": _num(pause_s / duration, 3) if duration > 0 else None,
                  "count": len(pauses), "threshold_s": pp["threshold_s"],
                  "total_s": _num(pause_s, 2)},
        "heart_rate": {"available": False},
        "segments": segments,
        "quality": audio_quality(duration, rms_dbfs, settings,
                                 snr_db=snr if math.isfinite(snr) else None, voiced_s=voiced_s),
        "diagnostics": {
            "rms_dbfs": _num(rms_dbfs, 2), "noise_floor_db": _num(noise, 2),
            "speech_level_db": _num(speech, 2), "snr_db": _num(snr, 2),
            "silence_threshold_db": _num(thr, 2), "voiced_s": _num(voiced_s, 2),
            "pitch_range_hz": [_num(p_floor, 1), _num(p_ceiling, 1)],
        },
    }

    if hr_path:
        from .heart_rate import analyse_heart_rate_aligned
        hr, aligned = analyse_heart_rate_aligned(hr_path, duration_s=duration,
                                                 resting_bpm=resting_bpm, settings=settings)
        result["heart_rate"] = hr
        for seg in segments:
            if aligned is None:
                seg["hr_mean_bpm"] = None
                continue
            w = aligned[(aligned.offset_s >= seg["start_s"]) & (aligned.offset_s < seg["end_s"])]
            seg["hr_mean_bpm"] = _num(w.bpm.mean(), 1) if len(w) else None
    return result
