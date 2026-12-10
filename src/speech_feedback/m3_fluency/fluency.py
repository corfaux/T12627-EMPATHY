"""FR-3.2, FR-3.3, FR-3.5."""
from __future__ import annotations
from pathlib import Path
import re
import yaml 
import soundfile as sf
from ..contracts import M3Result 
from .transcribe import transcribe_with_speech_time

# FR-3.3: Configurable filler list instead of hardcoded fillers. This can be found in config/fillers.yaml 
FILLERS_PATH = Path(__file__).resolve().parents[3] / "config" / "fillers.yaml"

def load_fillers(path: str | Path | None = None) -> list[str]:
    """
    Flatten every language list in fillers.yaml into one lowercase list. 
    The file maps a language code to a list of fillers, e.g. 
        en:["um", "uh", "you know"]
        fil:[]
    Empty or missing (null) language lists do not result in an error 
    """
    with open(path or FILLERS_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    fillers: list[str] = []
    for words in data.values():
        fillers.extend(str(w).strip().lower() for w in (words or []) if str(w).strip())
    return fillers

def count_fillers(text: str, fillers: list[str]) -> int:
    """
    Count filler occurences without double-counting overlapping phrases.
    Longer phrases are tried first in a single alternation, so a phrase like "ano kasi" is counted once instead of counting "ano and "kasi"
    """
    phrases = sorted({f.lower() for f in fillers}, key=len, reverse=True)
    if not phrases:
        return 0 
    pattern = r"\b(?:" + "|".join(re.escape(p) for p in phrases) + r")\b"
    return len(re.findall(pattern, text.lower()))

def words_per_minute(word_count: int, speaking_time_s: float) -> float:
    return word_count / (speaking_time_s / 60) if speaking_time_s > 0 else 0.0

def analyse_fluency(path: str, fillers: list[str] | None = None) -> M3Result:
    if fillers is None:
        fillers = load_fillers()

    # use the transcribe function with speech time included 
    transcript, language, confidence, speech_s = transcribe_with_speech_time(path)

    # Word count
    wordCount = len(transcript.split())

    # Filler word count
    fillerCount = count_fillers(transcript, fillers)

    # Audio duration
    total_duration_s = sf.info(path).duration
    speaking_time_s = speech_s if speech_s > 0 else total_duration_s

    # Words per min
    wpm = words_per_minute(wordCount, speaking_time_s)

    # Filler words per minute
    fpm = (
        fillerCount / (speaking_time_s / 60)
        if speaking_time_s > 0 else 0.0
    )

    return {
        "module": "m3_fluency",
        "file": path,
        "transcript": transcript,
        "language": language,
        "transcript_confidence": confidence,
        "speaking_time_s": round(speaking_time_s, 2),
        "wpm": round(wpm, 2),
        "filler_count": fillerCount,
        "filler_per_min": round(fpm, 2),
        "stub": False,
    }