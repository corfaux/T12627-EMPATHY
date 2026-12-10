"""FR-4.6: extract a feature baseline from a participant's calibration clip."""
def compute_baseline(calib_path: str) -> dict:
    from pathlib import Path
    from ..m2_features.acoustic import analyse_audio
    from ..m3_fluency.fluency import analyse_fluency
    p=Path(calib_path)
    if not p.exists(): raise FileNotFoundError(calib_path)
    acoustic=analyse_audio(str(p)); fluency=analyse_fluency(str(p))
    def as_dict(x): return dict(x) if isinstance(x,dict) else getattr(x,'__dict__',{})
    return {'calibration_file':str(p),'acoustic':as_dict(acoustic),'fluency':as_dict(fluency),'note':'Baseline is only as reliable as the feature modules and the short calibration clip.'}
