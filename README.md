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
 
Status as of 7 December 2026. Update this table as pieces land.
 
| Module | Owner | Responsibility | Status |
| --- | --- | --- | --- |
| **M1** UI | TBD | Upload or record, consent notice, results screen with graphs, self-report rating | Not started |
| **M2** Voice and heart rate | TBD | Parselmouth features, quality flag, heart-rate features | Heart-rate loader and tests done; acoustic features still stubbed |
| **M3** Transcript and fluency | TBD | Speech-to-text, WPM, filler counts, transcript confidence | Filler and WPM helpers done; transcription not chosen yet |
| **M4** Data and calibration | TBD | Audit, preprocessing, thresholds, reference labels, resting level, baselines | Heart-rate windows and summary done; everything else stubbed |
| **M5** Rules and feedback | Natt | Cue flags, indicator, abstain, feedback selection | Cue flagging done; indicator, feedback and segments stubbed |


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
 
### Installation
 
```bash
git clone https://github.com/corfaux/T12627-EMPATHY.git
cd T12627-EMPATHY
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
pytest
```
 
### Add the data
 
Get the recordings and heart-rate files from the team's shared folder (they are not in Git) and place them under `data/`:
 
```
data/raw/audio/        recordings
data/raw/hr/           presenter_01.csv ... presenter_13.csv, summary.csv
```
 
Heart-rate files have the columns `presenter, timestamp, heart_rate_bpm, motion_context, source`. Each file is already cut to
one presenter's recording window (see `config/presenter_windows.csv`).
 
---
 
## Usage
 
Run a module on its own:
 
```bash
python -m speech_feedback.m2_features.cli path/to/audio.wav --hr data/raw/hr/presenter_08.csv
python -m speech_feedback.m3_fluency.cli  path/to/audio.wav
```
 
Run the whole pipeline:
 
```python
from speech_feedback.pipeline import run_analysis
 
out = run_analysis(
    "data/processed/wav/presenter_08.wav",
    hr_path="data/raw/hr/presenter_08.csv",
)
print(out["result"]["indicator"])   # low / moderate / high / insufficient_evidence
print(out["result"]["feedback"])
```
 
Data scripts:
 
```bash
python scripts/run_audit.py          # writes data/logs/data_audit.csv
python scripts/build_thresholds.py   # writes config/thresholds.json
python scripts/evaluate.py           # compares indicators with reference labels
```
 
Functions still marked as stubs return `"stub": true` or raise `NotImplementedError` until their owner replaces them.
 
---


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

## Contributing
 
Branch naming, review rules and how to replace a stub are in [CONTRIBUTING.md](CONTRIBUTING.md).
 


