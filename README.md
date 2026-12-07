<h1 align="center">Speech Feedback Prototype</h1>

## About the project
 
Many students give a presentation once and get feedback once, with no chance to practice beforehand. Human coaching helps but
is not always available. This prototype is a practice tool that analyzes a recorded speech and gives structured, supportive feedback on delivery.
 
It combines three signals:
 
- **Voice:** pitch variation, loudness variation and pauses
- **Speech:** speaking pace (words per minute) and filler words from the transcript
- **Heart rate:** from a smartwatch, used as a supporting cue only
 
Simple, transparent rules combine these into a low, moderate or high *possible indicator of nervousness*, or an
"insufficient evidence" result, then pick one or two feedback comments from a fixed bank.
 
**Design principles**
 
- **Post-session only.** Nothing is shown while the user is speaking.
- **Possible indicators, not facts.** The system never diagnoses or labels the user as anxious.
- **Abstains when unsure.** Short, noisy or low-confidence recordings return "insufficient evidence".
- **Heart rate supports, never decides.** A heart-rate cue only counts together with a voice or speech cue.
- **No model training.** Engineered features and pretrained tools only; cutoffs come from our own recordings.

## How it works
 
```mermaid
flowchart LR
    REC[Recording] --> PRE[M4 preprocess to standard WAV]
    PRE --> M2[M2 voice and heart-rate features]
    PRE --> M3[M3 transcript and fluency]
    HR[Smartwatch heart-rate file] --> M2
    TH[M4 thresholds and baselines] --> M5
    M2 --> M5[M5 rules and feedback]
    M3 --> M5
    M5 --> M1[M1 results screen]
```
 
## Layout
| Module | Folder | Owner | Does |
|---|---|---|---|
| M2 | `m2_features` | TBD | Parselmouth acoustics + heart-rate features |
| M3 | `m3_fluency` | TBD | Speech-to-text, WPM, filler words |
| M4 | `m4_calibration` | TBD | Data audit, preprocessing, thresholds, labels, baseline |
| M5 | `m5_rules` | TBD | Cue flags, indicator, abstain, feedback selection |

M1 (UI) calls `pipeline.run_analysis(...)` and displays the returned dict.

## Built with
 
| Area | Tool |
| --- | --- |
| Language | Python 3.10+ |
| Voice analysis | [Parselmouth](https://github.com/YannickJadoul/Parselmouth) |
| Data handling | pandas, NumPy, openpyxl |
| Configuration | YAML and JSON in `config/` |
| Speech-to-text | To be chosen (`faster-whisper` or `openai-whisper`) |
| Audio conversion | ffmpeg |
| Testing | pytest |
 
## Project structure
 
```
.
├── config/                    Tunable values (edit these, not the code)
│   ├── settings.yaml          Audio, pause, quality and heart-rate settings
│   ├── thresholds.json        Low/high cutoffs per cue (written by M4, read by M5)
│   ├── fillers.yaml           Filler words per language
│   ├── feedback_bank.json     Pre-written feedback comments
│   └── presenter_windows.csv  Recording window per presenter
├── data/                      Git-ignored: recordings, heart rate, labels, logs
│   ├── raw/{audio,video,hr}/
│   ├── processed/wav/
│   ├── labels/
│   └── logs/
├── notebooks/                 Exploration only
├── scripts/
│   ├── run_audit.py           Audit every recording
│   ├── build_thresholds.py    Build config/thresholds.json
│   └── evaluate.py            Compare indicators with reference labels
├── src/speech_feedback/
│   ├── contracts.py           Shared data shapes (source of truth for module I/O)
│   ├── config.py              Config loaders
│   ├── pipeline.py            run_analysis(): the end-to-end entry point
│   ├── m2_features/           Voice and heart-rate features
│   ├── m3_fluency/            Transcript and fluency
│   ├── m4_calibration/        Audit, preprocessing, thresholds, baselines
│   └── m5_rules/              Cues, indicator, segments, feedback
├── tests/
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Getting started
 
### Prerequisites
 
- Python 3.10 or newer
- [ffmpeg](https://ffmpeg.org/) on your PATH (`brew install ffmpeg`, `sudo apt install ffmpeg` or `winget install ffmpeg`)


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

## Module Contracts
 
Modules talk **only** through the dicts in `src/speech_feedback/contracts.py`. They are plain dicts so they serialize to JSON.
No module imports another module's internals. A real implementation must not return `"stub": true`

## Data and privacy
 
- Recordings and heart rate come from our own participants. **Heart rate is health-related data.**
- `data/` is git-ignored. Never commit recordings, heart-rate files, transcripts or labels.
- Confirm participant consent covers analysis of recordings and heart-rate data before using any file.
- Nothing leaves the team's machines.


