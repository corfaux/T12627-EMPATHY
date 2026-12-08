"""FR-2.6: run M2 on its own.

    python -m speech_feedback.m2_features.cli data/raw/audio/08_audio.mp3 --hr data/raw/hr/presenter_08.csv
"""
import argparse
import json

from .acoustic import analyse_audio


def main(argv=None):
    p = argparse.ArgumentParser(description="M2 voice and heart-rate features")
    p.add_argument("audio", help="audio file (WAV, MP3, ...)")
    p.add_argument("--hr", help="smartwatch heart-rate file (.csv or .xlsx)")
    p.add_argument("--resting-bpm", type=float, help="resting heart rate from M4 (default: settings.rest_hr.method)")
    p.add_argument("--no-segments", action="store_true", help="omit per-segment values from the output")
    a = p.parse_args(argv)
    out = analyse_audio(a.audio, hr_path=a.hr, resting_bpm=a.resting_bpm)
    if a.no_segments:
        out.pop("segments", None)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
