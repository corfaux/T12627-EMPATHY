
"""FR-4.7/4.8: inspect HR files, align to recording windows, and estimate first-minute HR."""

from pathlib import Path
import pandas as pd


def inspect_heart_rate(
    hr_folder="data/raw/hr",
    windows_csv="config/presenter_windows.csv",
    out_csv="data/logs/hr_alignment.csv",
):
    windows = pd.read_csv(windows_csv)
    rows = []

    for _, w in windows.iterrows():
        pid = str(w["presenter"]).zfill(2)

        candidates = list(Path(hr_folder).glob(f"*{pid}*.csv"))
        if not candidates:
            candidates = list(Path(hr_folder).glob(f"presenter_{pid}.csv"))

        file = str(candidates[0]) if candidates else ""

        row = {
            "presenter": w["presenter"],
            "date": w.get("date", ""),
            "recording_start": w.get("start", ""),
            "recording_end": w.get("end", ""),
            "source": w.get("source", ""),
            "hr_file": file,
            "alignment_method": "Crop HR timestamps to configured recording window",
            "timestamp_column": "unknown",
            "bpm_column": "unknown",
            "sample_count": 0,
            "sampling_interval_s": "",
            "mean_bpm": "",
            "max_bpm": "",
            "resting_bpm": "",
            "resting_method": "Median HR during first 60 seconds of aligned recording; not confirmed resting HR",
            "notes": "",
        }

        if not file:
            row["notes"] = "No matching HR CSV found."
            rows.append(row)
            continue

        try:
            df = pd.read_csv(file)

            cols = [c.lower().strip() for c in df.columns]

            t = next(
                (
                    df.columns[i]
                    for i, c in enumerate(cols)
                    if any(k in c for k in ["timestamp", "time", "date"])
                ),
                None,
            )

            b = next(
                (
                    df.columns[i]
                    for i, c in enumerate(cols)
                    if any(k in c for k in ["bpm", "heart rate", "heartrate", "hr"])
                ),
                None,
            )

            row["timestamp_column"] = t or "not detected"
            row["bpm_column"] = b or "not detected"

            if not t or not b:
                row["notes"] = "Timestamp or BPM column not detected."
                rows.append(row)
                continue

            df[t] = pd.to_datetime(df[t], errors="coerce")
            df[b] = pd.to_numeric(df[b], errors="coerce")

            df = df.dropna(subset=[t, b])

            # Build the configured recording start and end timestamps.
            start = pd.to_datetime(
                f"{w['date']} {w['start']}"
            )
            end = pd.to_datetime(
                f"{w['date']} {w['end']}"
            )

            # Keep only HR readings within the speech recording window.
            aligned = df[
                (df[t] >= start) & (df[t] <= end)
            ].copy()

            aligned = aligned.sort_values(t)

            vals = aligned[b]
            row["sample_count"] = len(aligned)

            if len(vals):
                row["mean_bpm"] = round(float(vals.mean()), 2)
                row["max_bpm"] = round(float(vals.max()), 2)

                # First 60 seconds from recording start.
                first_minute_end = start + pd.Timedelta(seconds=60)

                first_minute = aligned[
                    (aligned[t] >= start)
                    & (aligned[t] < first_minute_end)
                ][b]

                if len(first_minute):
                    row["resting_bpm"] = round(
                        float(first_minute.median()), 2
                    )

            # Calculate sampling interval from aligned timestamps.
            diffs = aligned[t].diff().dt.total_seconds().dropna()

            if len(diffs):
                row["sampling_interval_s"] = round(
                    float(diffs.median()), 3
                )

            if len(aligned) == 0:
                row["notes"] = "No HR samples overlap the recording window."
            else:
                row["notes"] = (
                    f"{len(aligned)} aligned samples; "
                    "verify coverage and sensor quality."
                )

        except Exception as e:
            row["notes"] = str(e)

        rows.append(row)

    dest = Path(out_csv)
    dest.parent.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(rows).to_csv(dest, index=False)

    print(f"HR alignment report saved: {dest}")
    return rows
