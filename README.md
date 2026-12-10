<h1 align="center">Speech Feedback Prototype</h1>

<p align="center">
  Post-session public speaking feedback from voice, speech and heart rate.<br>
  Possible indicators of nervousness, not a diagnosis.
</p>

## Table of contents

1. [Team Members](#1-team-members)
2. [Project overview](#2-project-overview)
3. [Submission contents](#3-submission-contents)
4. [Tools and dependencies](#4-tools-and-dependencies)
5. [Setup and execution](#5-setup-and-execution)
6. [Expected outputs](#6-expected-outputs)
7. [Known limitations](#7-known-limitations)
8. [References](#8-references)
9. [Contributing](#9-contributing)


## 1. Team Members

All participants in this project are undergraduate students of the [Department of Software Technology](https://old.dlsu.edu.ph/colleges/ccs/academic-departments/software-technology/) at [De La Salle University](https://www.dlsu.edu.ph/).

**Niña Rica Abogadie**<br>
Email: nina_abogadie@dlsu.edu.ph

**Rachel Angeline Alba**<br>
Email: rachel_alba@dlsu.edu.ph

**Angel Arwen Reyes**<br>
Email: angel_arwen_reyes@dlsu.edu.ph

**Ashley Paulianna Reyes**<br>
Email: ashley_reyes@dlsu.edu.ph

**Gabriel Villas**<br>
Email: gabriel_villas@dlsu.edu.ph

This is the final project for the course **EMPATHY - Empathic Computing in Human-System Interaction**.

## 2. Project overview

<h2>Project: Developing an Adaptive Automated System for Public Speaking Skills Training</h2>

### The problem

Many students give a presentation once and get feedback once, with no chance to practice beforehand or iterate afterward.
Human coaching helps but is not always available on demand. Delivery also suffers when a speaker is nervous: pace, voice and
pauses change, and the same behavior (for example, speaking fast) can mean enthusiasm for one person and nervousness for
another. Generic advice, such as articles or videos, ignores that difference.

### Research question

> Can voice, speech and smartwatch heart-rate cues from a recorded practice speech be combined with transparent rules to
> flag **possible indicators of nervousness**, so that a system can give cautious, personalized, supportive feedback, and
> abstain when the evidence is not reliable enough?

### Computational approach

The prototype is a **batch pipeline** that analyzes the complete recording after it ends. It does not train a model.

1. **Preprocess** the recording to a standard mono WAV (M4).
2. **Extract voice features** with Parselmouth: pitch variation, loudness variation, pause ratio (M2).
3. **Extract heart-rate features** from the smartwatch file: mean and maximum BPM and change from the participant's resting level, with a coverage and plausibility check (M2).
4. **Transcribe** the speech with a pretrained speech-to-text model and compute words per minute and filler-word rate (M3).
5. **Set cutoffs** (low / high per feature) from the distribution of our own recordings, or compare with a user's own baseline from a calibration clip (M4).
6. **Flag cues** as typical, elevated or reduced, then apply **rules** to produce a low, moderate or high *possible indicator of nervousness*, or *insufficient evidence* (M5).
7. **Select one or two** pre-written feedback comments from a fixed bank (retrieval-based response) (M5).
8. **Show** the result after analysis finishes (M1).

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

### How the project maps to empathic computing

| Question | Our answer |
| --- | --- |
| What state does the system estimate? | Possible nervousness during a practice speech (low, moderate, high), or "insufficient evidence" |
| What evidence is observed? | Voice (pitch, loudness, pauses), speech (pace, fillers), heart rate (change from resting level) |
| Which modalities? | Audio, transcript and a physiological signal. Visual cues were dropped because most participants read their script from a phone. |
| How is it inferred? | Engineered features, thresholds from our recordings or the user's baseline, transparent rules |
| How does the system respond? | After the session only, with at most two supportive comments, worded as possible indicators |
| How is uncertainty handled? | The system abstains on short, noisy or low-confidence recordings; heart rate never decides alone |

### Design principles

- **Post-session only.** Nothing is shown while the user is speaking.
- **Possible indicators, not facts.** The system never diagnoses or labels the user as anxious.
- **Abstains when unsure.** Short, noisy or low-confidence recordings return "insufficient evidence".
- **Heart rate supports, never decides.** A heart-rate cue only counts together with a voice or speech cue.
- **No model training.** Engineered features and pretrained tools only; cutoffs come from our own recordings.
- **Fair to individual style.** A fast pace, higher pitch or pauses are never penalized by default; they are compared with the user's baseline or the group range.

## 3. Submission contents

### Repository layout

```
.
├── .streamlit/
│   └── config.toml            Streamlit base theme defaults (light mode & #2563eb accent)
├── app/                       M1 Streamlit web interface
│   ├── streamlit_app.py       Entry point, session state defaults, screen routing
│   ├── components/            Shared UI components
│   │   ├── chrome.py          Header (brand mark, step label, theme toggle) & footer
│   │   ├── consent_modal.py   Privacy & consent modal + declined-consent banner
│   │   └── metric_card.py     Measured-feature cards with threshold range markers
│   ├── services/
│   │   └── analyzer.py        Temp file handling, optional WAV prep, pipeline bridge
│   ├── styles/                Light/dark theme loader and stylesheets
│   │   ├── theme.py
│   │   ├── base.css
│   │   ├── widgets.css
│   │   └── components.css
│   └── views/                 Screen views
│       ├── upload_view.py     Consent gate, record now / upload file, HR & calibration inputs
│       ├── analyzing_view.py  Processing state + pipeline execution & screen routing
│       ├── results_view.py    Overview, transcript & key points, timeline, self-report
│       ├── abstain_view.py    Insufficient-evidence screen + reliable metrics + tip
│       └── error_view.py      Error recovery screen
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
├── tests/                     pytest suite
├── pyproject.toml
├── requirements.txt
├── CONTRIBUTING.md
└── README.md
```

### What each part is

| Path | Description |
| --- | --- |
| `app/` | Streamlit UI (M1): consent gate, in-app recording or file upload, analyzing state, results, abstain and error screens. Calls `pipeline.run_analysis()` via `app/services/analyzer.py`. |
| `.streamlit/config.toml` | Default Streamlit theme settings (light palette and `#2563eb` accent). |
| `src/speech_feedback/pipeline.py` | `run_analysis()` runs M2, M3 and M5 and returns one dict. The UI calls this. |
| `src/speech_feedback/contracts.py` | Plain-dict shapes shared by all modules, plus stubs. Modules talk **only** through these dicts and never import each other's internals. |
| `src/speech_feedback/m2_features/` | Voice features (`acoustic.py`), heart-rate features (`heart_rate.py`), quality flag (`quality.py`), command-line entry (`cli.py`). |
| `src/speech_feedback/m3_fluency/` | Speech-to-text wrapper (`transcribe.py`), words per minute and filler counts (`fluency.py`), command-line entry (`cli.py`). |
| `src/speech_feedback/m4_calibration/` | Data audit, preprocessing to standard WAV, thresholds, heart-rate alignment and resting level, per-user baseline. |
| `src/speech_feedback/m5_rules/` | Cue flagging (`cues.py`), indicator and abstain logic (`indicator.py`), sustained-pattern checks (`segments.py`), feedback selection (`feedback.py`). |
| `config/` | All tunable values. Nothing is hard-coded in the modules. |
| `scripts/` | Data audit, threshold building and evaluation scripts. |
| `tests/` | Tests for the contracts, filler and WPM helpers, heart-rate loading and the stub pipeline. |
| `CONTRIBUTING.md` | Branch naming, review rules and how to replace a stub. |

**Not in the repository:** participant recordings, heart-rate files, transcripts and interview labels 

### Module overview and ownership

| Module | Folder | Responsibility |
| --- | --- | --- |
| **M1** UI | `app/` | Consent notice, record or upload, results/abstain/error screens with graphs, self-report rating |
| **M2** Voice and heart rate | `m2_features` | Parselmouth features, quality flag, heart-rate features |
| **M3** Transcript and fluency | `m3_fluency` | Speech-to-text, WPM, filler counts, transcript confidence |
| **M4** Data and calibration | `m4_calibration` | Audit, preprocessing, thresholds, reference labels, resting level, baselines |
| **M5** Rules and feedback | `m5_rules` | Cue flags, indicator, abstain, feedback selection |

### Implementation status

As of 8 December 2026. _Update this table before submitting._

| Module | Done | Still stubbed or missing |
| --- | --- | --- |
| M1 | Streamlit UI (`app/`) wired to `run_analysis()` with consent modal, record/upload, results, abstain, error views and light/dark theme | Real outputs depend on M2–M5 replacing stubs |
| M2 | Parselmouth voice features (two-pass pitch, intensity SD, adaptive pause detection, voiced ratio), per-segment values, quality flag (short / quiet / noisy / too little voicing), heart rate aligned to the recording with first-minute resting fallback and its own quality block, CLI and tests | Resting level from M4 (FR-4.8) to replace the first-minute fallback |
| M3 | Filler counting and words-per-minute helpers and tests | Speech-to-text wrapper (model not chosen) |
| M4 | Heart-rate recording windows and per-presenter summary | Audit, preprocessing, thresholds, baselines, resting-level choice |
| M5 | Cue flagging | Indicator rules, abstain logic, segments, feedback selection, feedback comments |

### How M1 connects to M2–M5

The UI stays decoupled from module internals and exchanges data through `speech_feedback.pipeline.run_analysis()` and the contract dicts in `contracts.py`:

| Module | Connection to `app/` | What the UI reads or triggers |
| --- | --- | --- |
| **Pipeline** | `app/services/analyzer.py` | Saves uploaded/recorded bytes to temp files, loads `config/thresholds.json`, calls `run_analysis(audio_path, hr_path, calib_path, thresholds)`, and cleans up temp files afterward. |
| **M4** (`m4_calibration`) | `analyzer.py`, `metric_card.py` | Calls `to_standard_wav()` for non-WAV uploads (falls back to the raw path while stubbed). Reads `config/thresholds.json` for typical-range bars; passes `calib_path` into `run_analysis()` for `compute_baseline()`. |
| **M2** (`m2_features`) | `results_view.py`, `abstain_view.py`, `metric_card.py` | Displays `duration_s`, `pause.ratio`, `segments` (timeline chart), and `heart_rate` (`delta_from_rest_bpm`, `mean_bpm`, and HR time-series via `load_hr_file()` when `available` is `True`). |
| **M3** (`m3_fluency`) | `results_view.py`, `metric_card.py` | Displays `wpm`, `filler_per_min`, and `transcript` (in the **Transcript & key points** tab). |
| **M5** (`m5_rules`) | `analyzing_view.py`, `results_view.py`, `abstain_view.py` | Routes `indicator == "insufficient_evidence"` to `abstain_view.py` (with `abstain_reason`), and `"low"` / `"moderate"` / `"high"` to `results_view.py` (indicator scale and up to 2 `feedback` cards). Any exception routes to `error_view.py`. |

## 4. Tools and dependencies

### Languages and libraries

| Area | Tool | Version | Used for |
| --- | --- | --- | --- |
| Language | Python | 3.10+ | Whole prototype |
| Web UI | [Streamlit](https://streamlit.io/) | >= 1.40 | Interactive post-session UI (`app/`) |
| Voice analysis | [Parselmouth](https://github.com/YannickJadoul/Parselmouth) (`praat-parselmouth`) | >= 0.4.3 | Pitch, intensity, pauses |
| Data handling | pandas, NumPy | >= 2.0, >= 1.24 | Heart-rate files, feature tables |
| Spreadsheet I/O | openpyxl | >= 3.1 | Reading `.xlsx` heart-rate exports |
| Configuration | PyYAML, JSON | >= 6.0 | `config/` files |
| Testing | pytest | >= 7.4 | `tests/` |
| Audio conversion | [ffmpeg](https://ffmpeg.org/) | system install | Convert recordings to standard WAV |
| Packaging | setuptools (`src/` layout) | >= 61 | `pip install -e .` |

### Models

- **Speech-to-text:** one pretrained model, to be chosen after the language audit (`faster-whisper` or `openai-whisper`; see the commented lines in `requirements.txt`). No model is trained or fine-tuned in this project.
- **Rules:** a transparent rule set, not a learned model.

### UI

A modular Streamlit app in `app/` that presents a consent dialog, lets the user record in-browser or upload a speech recording (with optional smartwatch heart-rate and calibration files), and shows the post-session results, abstain, or error screens.

### Data

- **Recordings and interviews:** collected by the team from 13 presenters. Most presenters read a script from a phone.
- **Heart rate:** one file per presenter, from two sources: an Apple Watch export (`apple_watch`, a reading every few seconds) and a per-second exercise CSV (`exer_csv`). Columns: `presenter, timestamp, heart_rate_bpm, motion_context, source`. Each file is already cut to that presenter's recording window, listed in `config/presenter_windows.csv`. `data/raw/hr/summary.csv` lists readings, coverage and BPM range per presenter.
- **Reference studies** (not used as data in the code): Chollet et al. (2016) multimodal public speaking corpus.

#### Data and privacy

- Recordings and heart rate come from our own participants. **Heart rate is health-related data.**
- `data/` is git-ignored. Never commit recordings, heart-rate files, transcripts or labels.
- Confirm participant consent covers analysis of recordings and heart-rate data before using any file.
- Nothing leaves the team's machines.

## 5. Setup and execution

### Prerequisites

- Python 3.10 or newer
- [ffmpeg](https://ffmpeg.org/) on your PATH (`brew install ffmpeg`, `sudo apt install ffmpeg` or `winget install ffmpeg`)
- Git

### 1. Install

```bash
git clone https://github.com/corfaux/T12627-EMPATHY.git
cd T12627-EMPATHY
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
```

### 2. Run the tests (no data needed)

```bash
pytest
```

All tests should pass. They use stubs and small synthetic heart-rate files created on the fly.

### 3. Run the pipeline on stubs (no data needed)

```bash
python -c "from speech_feedback.pipeline import run_analysis; import json; print(json.dumps(run_analysis('demo.wav'), indent=2))"
```

This returns the three-part result (`m2`, `m3`, `result`). Stub modules accept any file name, so no recording is required. The
final indicator is `insufficient_evidence` until M5 is implemented.

### 4. Run with real data

Participant data is not in Git. Get the recordings and heart-rate files from the team and place them under `data/`:

```
data/raw/audio/        recordings
data/raw/hr/           presenter_01.csv ... presenter_13.csv, summary.csv
```

Run one module on its own:

```bash
python -m speech_feedback.m2_features.cli path/to/audio.wav --hr data/raw/hr/presenter_08.csv
python -m speech_feedback.m3_fluency.cli  path/to/audio.wav
python -m speech_feedback.m5_rules.cli --demo                   # for sample data
python -m speech_feedback.m5_rules.cli m2.json m3.json          # for real files once they exist
```

Run the whole pipeline from Python:

```python
from speech_feedback.pipeline import run_analysis

out = run_analysis(
    "data/processed/wav/presenter_08.wav",
    hr_path="data/raw/hr/presenter_08.csv",
)
print(out["result"]["indicator"])   # low / moderate / high / insufficient_evidence
print(out["result"]["feedback"])
```

### 5. Run the data scripts

```bash
python scripts/run_audit.py          # writes data/logs/data_audit.csv
python scripts/build_thresholds.py   # reads data/logs/features.csv, writes config/thresholds.json
python scripts/evaluate.py           # compares indicators with reference labels
```

Functions still marked as stubs return `"stub": true` or raise `NotImplementedError` until replaced.

### 6. Run the app

Make sure your virtual environment is active and `streamlit>=1.40` (listed in `requirements.txt`) plus `pip install -e .` are installed:

```bash
# macOS / Linux
source .venv/bin/activate
streamlit run app/streamlit_app.py
```

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
streamlit run app/streamlit_app.py
```

If `streamlit` is not recognized on Windows, run:

```powershell
python -m streamlit run app/streamlit_app.py
```

Open the URL printed in the terminal (by default `http://localhost:8501`).

> **Note while stubs are active:** `m5_rules/indicator.py` currently returns `insufficient_evidence`, so analyzing a recording will route to `abstain_view.py` (**Not enough evidence**) until M5's `decide()` is implemented.

### Configuration

Tunable values live in `config/`, not in the code.

| File | Contents |
| --- | --- |
| `settings.yaml` | Sample rate, minimum duration (20 s), pause length (0.5 s), quietness limit, transcript confidence limit, heart-rate coverage limit (0.5) and plausible BPM range, resting-level method, segment length |
| `thresholds.json` | Low/high cutoffs for `wpm`, `pause_ratio`, `filler_per_min`, `pitch_sd_hz`, `intensity_sd_db`, `hr_delta_bpm`. `null` means "no usable cutoff yet", and that cue counts as typical. |
| `fillers.yaml` | Filler words per language code |
| `feedback_bank.json` | Pre-written comments; each has an `id`, a `cue`, a `status` and `text` |
| `presenter_windows.csv` | `presenter, date, start, end, source, exer_bin` per recording |

## 6. Expected outputs

### Pipeline output

`run_analysis()` returns a dict with three keys. Modules exchange only the plain dicts defined in `src/speech_feedback/contracts.py`.

**Today (stubs):**

```json
{
  "module": "m5_rules",
  "indicator": "insufficient_evidence",
  "cues": [],
  "drivers": [],
  "feedback": [],
  "abstain_reason": "stub",
  "stub": true
}
```

**Target (all modules implemented), illustrative values:**

```json
{
  "m2": {
    "module": "m2_features",
    "duration_s": 62.4,
    "voiced_ratio": 0.71,
    "pitch": {"mean_hz": 188.0, "sd_hz": 31.5},
    "intensity_sd_db": 6.2,
    "pause": {"ratio": 0.18, "count": 24, "threshold_s": 0.5},
    "heart_rate": {"available": true, "mean_bpm": 112.0, "max_bpm": 130.0,
                   "resting_bpm": 90.0, "delta_from_rest_bpm": 22.0,
                   "coverage": 0.95, "implausible": false},
    "quality": {"flag": false, "reasons": []}
  },
  "m3": {
    "module": "m3_fluency",
    "language": "en",
    "transcript_confidence": 0.88,
    "wpm": 172.0,
    "filler_count": 9,
    "filler_per_min": 3.0,
    "quality": {"flag": false, "reasons": []}
  },
  "result": {
    "module": "m5_rules",
    "indicator": "moderate",
    "cues": [{"name": "wpm", "group": "fluency", "value": 172.0,
              "status": "elevated", "reference": "threshold_table"}],
    "drivers": ["wpm", "hr_delta_bpm"],
    "feedback": [{"id": "pace_fast", "text": "Your pace was faster than your usual in this recording. ..."}],
    "abstain_reason": null
  }
}
```

- `indicator` is `low`, `moderate`, `high` or `insufficient_evidence`.
- `cues[].group` is `acoustic`, `fluency` or `heart_rate`; `status` is `typical`, `elevated` or `reduced`.
- `drivers` lists the cues that produced the decision, so the result can be explained.
- At most two feedback items are returned, worded as possible indicators and never as a diagnosis.

### Results screen

After analysis finishes, the app shows:

- the indicator ("possible indicator of nervousness: moderate") or an "insufficient evidence" message with the reason;
- one or two priority feedback points;
- the measured values (words per minute, pause ratio, fillers per minute, heart-rate change from resting level), each as a number and range indicator, plus an optional heart-rate chart;
- transcript & key points checklist and recording timeline tabs;
- a short self-report rating (1 to 5) and JSON results export.

### File outputs

| Output | Produced by | Contents |
| --- | --- | --- |
| `data/logs/data_audit.csv` | `scripts/run_audit.py` | One row per recording: usable or not, length, audio quality, language, scripted or spontaneous |
| `data/logs/features.csv` | M4 feature extraction | One row per usable recording with all measured features |
| `config/thresholds.json` | `scripts/build_thresholds.py` | Low/high cutoffs per cue, from the distribution of our recordings |
| Evaluation output | `scripts/evaluate.py` | Counts, abstain rate and agreement between the system's indicator and each participant's reference label |
| `data/raw/hr/summary.csv` | Provided with the data | Readings, coverage and BPM range per presenter |

Evaluation is reported as counts and agreement, not statistical claims, because the sample is small. Some participants are held
out of threshold-building so tuning and testing do not use the same people.

## 7. Known limitations

### Incomplete features

See the [implementation status table](#implementation-status). In short: voice features, speech-to-text, preprocessing,
thresholds, the indicator rules and the feedback comments are not finished. While `thresholds.json` holds `null`
values, every cue is treated as typical, so results are not meaningful.

### Limitations of the approach

- **Voice, transcript and heart rate only.** Visual cues were dropped because most participants read a script from a phone.
- **Read speech.** Scripted reading changes pace, pitch and fillers compared with spontaneous speaking, so cutoffs may not carry over.
- **Heart rate is a noisy proxy.** Wrist sensors are noisy, and heart rate also rises with speaking effort, movement, caffeine and fitness, not only nervousness. It is judged against each participant's resting level and used only as supporting evidence.
- **Uneven heart-rate coverage.** Several Apple Watch files are sparse, and at least one presenter has no readings (see `data/raw/hr/summary.csv`).
- **Small sample.** Cutoffs from our recordings may not represent other speakers, accents or languages.
- **Reference labels are approximate.** Interview and self-report labels are subjective.
- **Same data for tuning and testing** unless participants are held out.
- **Indicators only.** The system does not detect nervousness or diagnose anything.

### Implementation constraints

- The prototype analyzes finished recordings only; there is no live feedback.
- Participant data cannot be shared, so reviewers can run the stubs and tests but not the full analysis without the team's files.
- The default settings in `config/settings.yaml` are placeholders until M4 confirms them on the pilot recordings.

## 8. References

- Goberman et al. (2011): acoustic speech characteristics and public speaking anxiety
- Hofmann & DiBartolo (2000): Self-Statements During Public Speaking (SSPS) scale
- Chollet et al. (2016): multimodal corpus for the assessment of public speaking ability and anxiety
- Tanaka et al.: automated trainer experiment on audio and visual features

## 9. Contributing

Branch naming, review rules and how to replace a stub are in [CONTRIBUTING.md](CONTRIBUTING.md).
