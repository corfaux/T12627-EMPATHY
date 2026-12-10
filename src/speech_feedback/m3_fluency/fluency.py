"""FR-3.2, FR-3.3, FR-3.5."""
from __future__ import annotations
import re
import soundfile as sf
from ..contracts import M3Result, stub_m3
from .transcribe import transcribe

FILLERS = [
    # English
    "um", "uh", "umm", "ah", "hmm",
    "er", "erm", "you know", "i mean",
    "well", "like", "basically", "actually",

    # Filipino
    "ano", "ewan", "kasi", "parang",
    "bale", "diba", "eh", "teka",
    "yun", "ganun", "so ayun", "ano kasi",
    "basta"
]

def count_fillers(text: str, fillers: list[str]) -> int:
    t = text.lower()
    return sum(len(re.findall(rf"\b{re.escape(f.lower())}\b", t)) for f in fillers)


def words_per_minute(word_count: int, speaking_time_s: float) -> float:
    return word_count / (speaking_time_s / 60) if speaking_time_s > 0 else 0.0


def analyse_fluency(path: str) -> M3Result:
    """TODO(M3 owner): transcribe(path) -> compute wpm/fillers. Stub for now."""
    transcript, language, confidence = transcribe(path)

    # Word count
    wordCount = len(transcript.split())

    # Filler word count
    fillerCount = count_fillers(transcript, FILLERS)

    # Audio duration
    audioInfo = sf.info(path)
    speakingTime = audioInfo.duration

    # Words per min
    wpm = words_per_minute(wordCount, speakingTime)

    # Filler words per minute
    fpm = (
        fillerCount / (speakingTime / 60)
        if speakingTime > 0 else 0.0
    )


    return {
        "module": "m3_fluency",
        "file": path,
        "transcript": transcript,
        "language": language,
        "transcript_confidence": confidence,
        "speaking_time_s": speakingTime,
        "wpm": round(wpm, 2),
        "filler_count": fillerCount,
        "filler_per_min": round(fpm, 2),
        "stub": False,
    }
