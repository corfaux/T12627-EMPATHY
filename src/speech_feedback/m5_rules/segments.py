"""FR-5.6: check sustained patterns across segments instead of single spikes."""
from __future__ import annotations 

def is_sustained(values: list[float], bounds: dict, status: str, min_run: int = 2) -> bool:
    # True if >= min_run consecutive segments fall outside bounds in the same direction as status 
    run = 0 
    for v in values:
        out = v > bounds["high"] if status == "elevated" else v < bounds["low"]
        run = run + 1 if out else 0
        if run >= min_run:
            return True
    return False 