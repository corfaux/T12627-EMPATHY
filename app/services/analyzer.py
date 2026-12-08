from __future__ import annotations

import os
from pathlib import Path
import tempfile
import pandas as pd

from speech_feedback.config import load_thresholds
from speech_feedback.m2_features.heart_rate import load_hr_file
from speech_feedback.pipeline import run_analysis


def save_uploaded_bytes(data: bytes, suffix: str) -> str:
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(data)
        return tmp.name


def maybe_preprocess_wav(audio_path: str) -> str:
    """Use M4 to_standard_wav if implemented; otherwise pass raw path to stubs."""
    if audio_path.lower().endswith(".wav"):
        return audio_path
    try:
        from speech_feedback.m4_calibration.preprocess import to_standard_wav

        wav_path = f"{audio_path}.wav"
        return to_standard_wav(audio_path, wav_path)
    except NotImplementedError:
        return audio_path


def format_duration(seconds: float | None) -> str:
    if not seconds or seconds <= 0:
        return "0:00 MIN"
    total = int(round(seconds))
    return f"{total // 60}:{total % 60:02d} MIN"


def run_speech_analysis(
    audio_path: str,
    hr_path: str | None = None,
    calib_path: str | None = None,
) -> dict:
    prepared_audio = maybe_preprocess_wav(audio_path)
    prepared_calib = maybe_preprocess_wav(calib_path) if calib_path else None
    thresholds = load_thresholds()

    output = run_analysis(
        audio_path=prepared_audio,
        hr_path=hr_path,
        calib_path=prepared_calib,
        thresholds=thresholds,
    )

    hr_series: pd.DataFrame | None = None
    if hr_path and os.path.exists(hr_path):
        try:
            hr_series = load_hr_file(hr_path)
        except Exception:
            hr_series = None

    output["hr_series"] = hr_series
    output["duration_label"] = format_duration(output.get("m2", {}).get("duration_s"))
    return output


def cleanup_temp_paths(*paths: str | None) -> None:
    for p in paths:
        if p and Path(p).exists():
            try:
                Path(p).unlink()
            except OSError:
                pass