"""FR-3.1, FR-3.4. TODO(M3 owner): wrap ONE pretrained speech-to-text model.
Return (text, language, confidence). Check it handles the languages in the recordings."""

import whisper
model = whisper.load_model("small")
  
def transcribe(path: str) -> tuple[str, str, float]:
    result = model.transcribe(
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
    text = result["text"]

    # Extract detected language
    language = result["language"]

    # Calculate average log probability
    segments = result["segments"]

    if segments:
        confidence = sum(
            segment["avg_logprob"] for segment in segments
        ) / len(segments)
    else:
        confidence = 0.0

    return text, language, confidence

