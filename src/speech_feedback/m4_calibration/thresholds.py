"""FR-4.3/4.4: summarize extracted feature CSV and create group cutoffs."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

FEATURES={'wpm':['wpm','words_per_minute'],'pause_ratio':['pause_ratio'],'filler_per_min':['filler_per_min'],'pitch_sd_hz':['pitch_sd_hz','pitch_sd'],'intensity_sd_db':['intensity_sd_db','intensity_sd'],'hr_delta_bpm':['hr_delta_bpm','heart_rate_delta_bpm']}

def _find_col(df, options):
    for c in options:
        if c in df.columns: return c
    return None

def build_threshold_table(features_csv: str, out_json: str) -> None:
    path=Path(features_csv)
    if not path.exists(): raise FileNotFoundError(f'{features_csv} not found. Run M2/M3 and combine their outputs into features.csv first.')
    df=pd.read_csv(path); result={'_note':'Generated from available feature data. Small sample cutoffs are exploratory, not universal nervousness measures.','features':{},'by_speech_type':{}}
    for feature,aliases in FEATURES.items():
        col=_find_col(df,aliases)
        if not col: result['features'][feature]={'low':None,'high':None,'median':None,'p25':None,'p75':None,'source_column':None}; continue
        vals=pd.to_numeric(df[col],errors='coerce').dropna()
        if vals.empty: stats={k:None for k in ['low','high','median','p25','p75']}
        else: stats={'low':float(vals.quantile(.25)),'high':float(vals.quantile(.75)),'median':float(vals.median()),'p25':float(vals.quantile(.25)),'p75':float(vals.quantile(.75))}
        stats['source_column']=col; stats['n']=int(vals.count()); result['features'][feature]=stats
    # Separate distributions for scripted/spontaneous samples when labels are present.
    speech_col=_find_col(df,['speech_type','scripted_or_spontaneous'])
    if speech_col:
        for group,subset in df.groupby(speech_col):
            group_stats={}
            for feature,aliases in FEATURES.items():
                col=_find_col(subset,aliases)
                vals=pd.to_numeric(subset[col],errors='coerce').dropna() if col else pd.Series(dtype=float)
                group_stats[feature]={'low':float(vals.quantile(.25)),'high':float(vals.quantile(.75)),'median':float(vals.median()),'n':int(vals.count())} if len(vals) else {'low':None,'high':None,'median':None,'n':0}
            result['by_speech_type'][str(group)]=group_stats
    dest=Path(out_json); dest.parent.mkdir(parents=True,exist_ok=True); dest.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(f'Threshold table saved to {dest}')
