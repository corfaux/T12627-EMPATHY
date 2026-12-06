"""FR-2.1 to FR-2.4. TODO(M2 owner): replace stub with Parselmouth features."""
from ..contracts import M2Result, stub_m2


def analyse_audio(path: str, hr_path: str | None = None) -> M2Result:
    result = stub_m2(path)
    if hr_path:
        from .heart_rate import analyse_heart_rate
        result["heart_rate"] = analyse_heart_rate(hr_path)
    return result
