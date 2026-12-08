import streamlit as st

def _compute_position(value: float | None, bounds: dict | None, fallback_pct: int = 50) -> int:
    if value is None or not bounds:
        return fallback_pct
    low, high = bounds.get("low"), bounds.get("high")
    if low is None or high is None or high <= low:
        return fallback_pct
    span = high - low
    pct = 25 + ((value - low) / span) * 45
    return int(max(4, min(96, round(pct))))


def _range_label(bounds: dict | None, unit: str = "", pct: bool = False) -> str:
    if not bounds or bounds.get("low") is None or bounds.get("high") is None:
        return "Typical range pending M4 calibration"
    low, high = bounds["low"], bounds["high"]
    if pct:
        return f"{low * 100:.0f}–{high * 100:.0f}% typical range"
    return f"{low:g}–{high:g}{unit} typical range"


def render_metric_cards(m2: dict, m3: dict, thresholds: dict, include_hr: bool = True) -> None:
    wpm = m3.get("wpm")
    pause_ratio = m2.get("pause", {}).get("ratio")
    filler_pm = m3.get("filler_per_min")
    hr = m2.get("heart_rate", {})
    hr_delta = hr.get("delta_from_rest_bpm") if hr.get("available") else None

    cards = [
        {
            "label": "Words per minute",
            "value": f"{wpm:.0f}" if wpm is not None else "—",
            "range": _range_label(thresholds.get("wpm")),
            "pos": _compute_position(wpm, thresholds.get("wpm")),
        },
        {
            "label": "Pause ratio",
            "value": f"{pause_ratio * 100:.0f}%" if pause_ratio is not None else "—",
            "range": _range_label(thresholds.get("pause_ratio"), pct=True),
            "pos": _compute_position(pause_ratio, thresholds.get("pause_ratio")),
        },
        {
            "label": "Filler words / min",
            "value": f"{filler_pm:.1f}" if filler_pm is not None else "—",
            "range": _range_label(thresholds.get("filler_per_min")),
            "pos": _compute_position(filler_pm, thresholds.get("filler_per_min")),
        },
    ]

    if include_hr:
        cards.append(
            {
                "label": "Heart rate change",
                "value": f"{hr_delta:+.0f} bpm" if hr_delta is not None else "N/A",
                "range": "From resting rate" if hr.get("available") else "No smartwatch data added",
                "pos": _compute_position(hr_delta, thresholds.get("hr_delta_bpm")),
            }
        )

    cols = st.columns(len(cards))
    for col, card in zip(cols, cards):
        with col:
            st.html(
                f"""
                <div class="sf-metric">
                  <p class="sf-metric-label">{card['label']}</p>
                  <strong class="sf-metric-val">{card['value']}</strong>
                  <div class="sf-range">
                    <span class="sf-range-typical"></span>
                    <i class="sf-range-pin" style="left:{card['pos']}%;"></i>
                  </div>
                  <small class="sf-muted-small">{card['range']}</small>
                </div>
                """
            )