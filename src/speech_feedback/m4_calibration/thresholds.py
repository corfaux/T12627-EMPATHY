"""FR-4.3, FR-4.4: run M2/M3 on usable recordings, compute median and percentiles per feature,
write config/thresholds.json with low/high cutoffs. Keep scripted and spontaneous speech separate."""


def build_threshold_table(features_csv: str, out_json: str) -> None:
    raise NotImplementedError
