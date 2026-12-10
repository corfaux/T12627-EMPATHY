"""Run M4 preprocessing/audit and collect M2/M3 outputs into a feature CSV.

Usage: python scripts/run_m4_pipeline.py [data/raw/audio] [data/logs/features.csv]
M2/M3 currently return stub results until their owners implement extraction.
"""
from __future__ import annotations
import csv, sys
from pathlib import Path
from speech_feedback.m4_calibration.audit import audit_folder
from speech_feedback.m4_calibration.preprocess import to_standard_wav
from speech_feedback.m2_features.acoustic import analyse_audio
from speech_feedback.m3_fluency.fluency import analyse_fluency
import re

AUDIO_EXTS={'.wav','.mp3','.m4a','.aac','.flac','.ogg','.mp4','.mov','.webm'}
FIELDS=['file','m2_stub','m3_stub','duration_s','pitch_sd_hz','intensity_sd_db','pause_ratio','wpm','filler_count','filler_per_min','hr_mean_bpm','hr_max_bpm','hr_delta_bpm']

def main():
    root=Path(__file__).resolve().parents[1]
    raw=Path(sys.argv[1]) if len(sys.argv)>1 else root/'data/raw/audio'
    out=Path(sys.argv[2]) if len(sys.argv)>2 else root/'data/logs/features.csv'
    if not raw.exists(): raise SystemExit(f'Audio folder not found: {raw}')
    files=sorted(p for p in raw.rglob('*') if p.is_file() and p.suffix.lower() in AUDIO_EXTS)
    audit_folder(str(raw), str(root/'data/logs/data_audit.csv'))
    normalized=root/'data/processed/audio'; normalized.mkdir(parents=True,exist_ok=True)
    for source in files:
        target=normalized/(source.stem+'.wav')
        to_standard_wav(str(source),str(target))
    rows=[]
    for path in sorted(p for p in normalized.rglob('*.wav') if p.is_file()):
        num = re.match(r"(\d+)", path.stem)
        hr_file = root / f"data/raw/hr/presenter_{int(num.group(1)):02d}.csv" if num else None
        hr_path = str(hr_file) if hr_file and hr_file.exists() else None
        m2 = analyse_audio(str(path), hr_path=hr_path)
        m3 = analyse_fluency(str(path))
        pitch = m2.get('pitch') or {}
        pause = m2.get('pause') or {}
        hr = m2.get('heart_rate') or {}
        rows.append({'file':str(path.relative_to(root)),'m2_stub':m2.get('stub',False),'m3_stub':m3.get('stub',False),'duration_s':m2.get('duration_s'),'pitch_sd_hz':pitch.get('sd_hz'),'intensity_sd_db':m2.get('intensity_sd_db'),'pause_ratio':pause.get('ratio'),'wpm':m3.get('wpm'),'filler_count':m3.get('filler_count'),'filler_per_min':m3.get('filler_per_min'),'hr_mean_bpm':hr.get('mean_bpm'),'hr_max_bpm':hr.get('max_bpm'),'hr_delta_bpm':hr.get('delta_from_rest_bpm')})
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS); writer.writeheader(); writer.writerows(rows)
    print(f'Found {len(files)} source audio/video files; processed {len(rows)} WAV files.')
    if any(r['m2_stub'] or r['m3_stub'] for r in rows): print('WARNING: M2/M3 stubs detected. CSV schema is ready, but real feature values require module implementation.')
    print(f'Feature dataset: {out}')
if __name__=='__main__': main()
