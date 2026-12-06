# Speech Feedback Prototype

Post-session public-speaking feedback: voice, speech and heart rate
are combined by rules into a *possible indicator of nervousness* or "insufficient evidence".
Not a diagnosis. See the project draft for scope and ethics.

## Layout
| Module | Folder | Owner | Does |
|---|---|---|---|
| M2 | `m2_features` | TBD | Parselmouth acoustics + heart-rate features |
| M3 | `m3_fluency` | TBD | Speech-to-text, WPM, filler words |
| M4 | `m4_calibration` | TBD | Data audit, preprocessing, thresholds, labels, baseline |
| M5 | `m5_rules` | TBD | Cue flags, indicator, abstain, feedback selection |

M1 (UI) calls `pipeline.run_analysis(...)` and displays the returned dict.


## Setup
```
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
pytest
```

## Run a module on its own (FR-2.6, FR-3.5)
```
python -m speech_feedback.m2_features.cli  path/to/audio.wav [--hr path/to/hr.xlsx]
python -m speech_feedback.m3_fluency.cli   path/to/audio.wav
```
Stubbed functions return `"stub": true`. Remove that key when you replace the stub.

## Heart-rate files
`data/hr_by_presenter/` (columns: presenter, timestamp, heart_rate_bpm, motion_context, source). Windows are in
`config/presenter_windows.csv`. The loader (`m2_features/heart_rate.py`) reads those files.

## Rules for the team
- Modules talk only through the dicts in `contracts.py`. No module imports another module's internals.
- Thresholds live in `config/thresholds.json` (written by M4, read by M5). Never hard-code cutoffs.
- `data/` is git-ignored. Never commit recordings, heart-rate files or transcripts.
