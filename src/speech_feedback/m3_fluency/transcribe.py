"""FR-3.1, FR-3.4. Wraps ONE pretrained speech-to-text model (Whisper).

Contract: transcribe(path) -> (text, language, confidence)

- confidence is a 0-1 score (exp of the duration-weighted mean avg_logprob), matching what M5 expects for 'min_transcript_confidence'
- transcribe_with_speech_time(path) also returns the summed duration of Whisper's
  speech segments (excludes long silences), for callers that need speaking time
"""
from __future__ import annotations
import math
import whisper
_model = None 

def _get_model(): 
    # Lazy load 
    global _model 
    if _model is None:
        _model = whisper.load_model("small")
    return _model 

def _segment_duration(segment: dict) -> float: 
    return max(segment["end"] - segment["start"], 0.0)

def _confidence(segments: list[dict]) -> float: 
    # Duration-weighted mean avg_logprob mapped to a 0-1 confidence score similar to m5 
    if not segments:
        return 0.0
    total = sum(_segment_duration(s) for s in segments)
    if total > 0: 
        mean_lp = sum(s["avg_logprob"] * _segment_duration(s) for s in segments) / total
    else:
        mean_lp = sum(s["avg_logprob"] for s in segments) / len(segments)
    return round(min(max(math.exp(mean_lp), 0.0), 1.0), 4)

def _speaking_time(segments: list[dict]) -> float: 
    return sum(_segment_duration(s) for s in segments)

def transcribe_with_speech_time(path: str) -> tuple[str, str, float, float]:
    result = _get_model().transcribe(
        path,
        initial_prompt=(
            "This is a spontaneous public speaking recording. "
            "Transcribe the speech accurately and preserve spoken "
            "filler words and expressions, including um, uh, "
            "ah, hmm, and other hesitations. "
            "The speaker may switch between English and Filipino "
            "(Tagalog). Preserve both languages and the original wording. "
        )
    )
    
     # Extract transcription
    text = result["text"].strip()

    # Extract detected language
    language = result["language"]

    # Calculate average log probability
    segments = result["segments"]

    return text, language, _confidence(segments), _speaking_time(segments)

def transcribe(path: str) -> tuple[str, str, float]:
    text, language, confidence, _ = transcribe_with_speech_time(path)
    return text, language, confidence