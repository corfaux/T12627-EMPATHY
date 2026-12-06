"""FR-5.4, FR-5.5: pick 1-2 comments from config/feedback_bank.json, ranked by distance from threshold/baseline."""
from ..config import load_feedback_bank


def select_feedback(cues: list[dict], k: int = 2) -> list[dict]:
    raise NotImplementedError
