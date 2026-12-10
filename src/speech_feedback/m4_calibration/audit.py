
"""FR-4.1: audit raw files and produce data/logs/data_audit.csv."""
from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path
import wave

AUDIO_EXTS = {
    '.wav', '.mp3', '.m4a', '.aac', '.flac',
    '.ogg', '.mp4', '.mov', '.webm'
}


def _audio_info(path: Path):
    duration = None
    sr = None
    channels = None
    quality = 'unknown'
    error = ''

    try:
        if path.suffix.lower() == '.wav':
            with wave.open(str(path), 'rb') as w:
                duration = w.getnframes() / float(w.getframerate())
                sr = w.getframerate()
                channels = w.getnchannels()

        else:
            cmd = [
                'ffprobe',
                '-v', 'error',
                '-select_streams', 'a:0',
                '-show_entries',
                'format=duration:stream=sample_rate,channels',
                '-of', 'json',
                str(path)
            ]

            out = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=20
            )

            if out.returncode == 0:
                info = json.loads(out.stdout)

                fmt = info.get('format', {})
                streams = info.get('streams', [])

                if fmt.get('duration'):
                    duration = float(fmt['duration'])

                if streams:
                    sr = int(streams[0]['sample_rate'])
                    channels = int(streams[0]['channels'])

            else:
                error = out.stderr.strip()[:250]

        if duration is not None:
            quality = 'usable' if duration >= 20 else 'too_short'

    except Exception as e:
        error = str(e)[:250]

    return duration, sr, channels, quality, error


def audit_folder(folder: str, out_csv: str) -> None:
    root = Path(folder)
    rows = []

    for p in sorted(root.rglob('*')):
        if not p.is_file() or p.suffix.lower() not in AUDIO_EXTS:
            continue

        duration, sr, ch, q, err = _audio_info(p)

        rows.append({
            'file': str(p),
            'presenter': p.stem,
            'usable': bool(duration and duration >= 20),
            'duration_s': round(duration, 3) if duration else '',
            'sample_rate': sr or '',
            'channels': ch or '',
            'audio_quality': q,
            'language': 'unknown (confirm from transcript/interview)',
            'speech_type': 'unknown (confirm scripted/spontaneous)',
            'notes': err
        })

    dest = Path(out_csv)
    dest.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        'file',
        'presenter',
        'usable',
        'duration_s',
        'sample_rate',
        'channels',
        'audio_quality',
        'language',
        'speech_type',
        'notes'
    ]

    with dest.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    print(f'Audit saved: {dest} ({len(rows)} audio files found)')
