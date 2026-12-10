"""FR-4.2: standardize media to mono, 16 kHz WAV using ffmpeg."""
from pathlib import Path
import subprocess

def to_standard_wav(src: str, dst: str) -> str:
    source=Path(src); target=Path(dst); target.parent.mkdir(parents=True,exist_ok=True)
    if not source.exists(): raise FileNotFoundError(src)
    cmd=['ffmpeg','-y','-i',str(source),'-vn','-ac','1','-ar','16000','-sample_fmt','s16',str(target)]
    try: result=subprocess.run(cmd,capture_output=True,text=True,check=False)
    except FileNotFoundError as e: raise RuntimeError('ffmpeg is required. Install it and ensure it is on PATH.') from e
    if result.returncode or not target.exists(): raise RuntimeError(f'ffmpeg conversion failed: {result.stderr[-1000:]}')
    return str(target)
