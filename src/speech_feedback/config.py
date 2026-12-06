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
    return json.loads((path or CONFIG_DIR / "thresholds.json").read_text())


def load_feedback_bank() -> list[dict]:
    return json.loads((CONFIG_DIR / "feedback_bank.json").read_text())["entries"]
