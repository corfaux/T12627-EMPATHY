"""Load settings, thresholds, fillers and feedback bank from /config."""
import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"


def load_settings() -> dict:
    return yaml.safe_load((CONFIG_DIR / "settings.yaml").read_text())


def load_fillers() -> dict:
    return yaml.safe_load((CONFIG_DIR / "fillers.yaml").read_text())


def load_thresholds(path: Path | None = None) -> dict:
    data = json.loads((path or CONFIG_DIR / "thresholds.json").read_text())
    return data.get("features", data)

def load_presenter_windows(path: Path | None = None) -> dict[int, dict]:
    """{presenter: {"start": "YYYY-MM-DD HH:MM:SS", "end": ..., "source": ...}} from presenter_windows.csv."""
    import csv
    p = path or CONFIG_DIR / "presenter_windows.csv"
    if not p.exists():
        return {}
    with p.open(newline="") as f:
        return {int(r["presenter"]): {"start": f"{r['date']} {r['start']}", "end": f"{r['date']} {r['end']}",
                                      "source": r.get("source")}
                for r in csv.DictReader(f) if r.get("presenter")}


def load_feedback_bank() -> list[dict]:
    return json.loads((CONFIG_DIR / "feedback_bank.json").read_text())["entries"]
