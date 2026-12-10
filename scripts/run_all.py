"""Run every processed recording through the pipeline, with and without heart rate."""
import csv, json, re
from pathlib import Path

from speech_feedback.config import load_thresholds
from speech_feedback.m2_features.acoustic import analyse_audio
from speech_feedback.m3_fluency.fluency import analyse_fluency
from speech_feedback.m5_rules.indicator import decide

root = Path(__file__).resolve().parents[1]
thresholds = load_thresholds()
rows = []

for wav in sorted((root / "data/processed/audio").glob("*.wav")):
    num = re.match(r"(\d+)", wav.stem)
    hr = root / f"data/raw/hr/presenter_{int(num.group(1)):02d}.csv" if num else None
    hr_path = str(hr) if hr and hr.exists() else None

    m3 = analyse_fluency(str(wav))                      # slow, run once per file
    for mode, hp in (("with_hr", hr_path), ("no_hr", None)):
        if mode == "with_hr" and hp is None:
            continue                                   # no HR file for this presenter
        m2 = analyse_audio(str(wav), hr_path=hp)
        res = decide(m2, m3, thresholds=thresholds)
        rows.append({
            "file": wav.name,
            "mode": mode,
            "indicator": res["indicator"],
            "abstain_reason": res.get("abstain_reason"),
            "drivers": ";".join(res.get("drivers", [])),
            "cues": json.dumps({c["name"]: c["status"] for c in res["cues"]}),
            "transcript_confidence": m3.get("transcript_confidence"),
            "feedback": " | ".join(f["id"] for f in res.get("feedback", [])),
        })
        print(wav.name, mode, "->", res["indicator"], flush=True)

dest = root / "data/logs/results.csv"
dest.parent.mkdir(parents=True, exist_ok=True)
with dest.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("Saved", dest)