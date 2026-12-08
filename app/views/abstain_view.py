import json
import pandas as pd
import streamlit as st

from speech_feedback.config import load_thresholds
from components.chrome import render_footer, render_header
from components.metric_card import render_metric_cards


def render_abstain_view() -> None:
    output = st.session_state.analysis or {}
    m2 = output.get("m2", {})
    m3 = output.get("m3", {})
    result = output.get("result", {})
    hr_series = output.get("hr_series")
    thresholds = load_thresholds()

    render_header("Analysis complete")

    st.html(
        f"""
        <p class="sf-eyebrow">PRACTICE SPEECH · {output.get('duration_label', '0:00 MIN')}</p>
        <h1 style="margin-bottom:6px;">Your results</h1>
        <p style="color:var(--muted); margin-bottom:20px;">We measured what we could reliably identify.</p>
        """
    )

    tab_overview, tab_timeline = st.tabs(["Overview", "Recording timeline"])

    with tab_overview:
        reason = result.get("abstain_reason") or "The recording did not provide enough reliable signal."
        st.html(
            f"""
            <div class="sf-surface-card" style="border:2px solid var(--ink); display:grid; grid-template-columns:64px 1fr; gap:20px; align-items:start;">
              <div class="sf-circle-icon">?</div>
              <div>
                <p class="sf-eyebrow">LIMITED SIGNAL</p>
                <h2 style="margin:0 0 8px;">Not enough evidence to say how nervous the delivery may have been</h2>
                <p style="color:var(--muted); margin:0;">
                  Reason: <strong>{reason}</strong>. This is not a reflection of your speaking ability.
                </p>
              </div>
            </div>
            """
        )

        st.html('<p class="sf-eyebrow">AVAILABLE DATA</p><h2 style="margin:0 0 12px;">What we could still measure</h2>')
        render_metric_cards(m2, m3, thresholds, include_hr=False)

        with st.container(border=True):
            st.caption("TIP")
            st.markdown("**Try a slightly longer recording**")
            st.caption(
                "Record at least one minute in a quiet space, with your microphone close enough to hear "
                "your voice clearly. A complete opening and first main point is plenty."
            )

        with st.container(border=True):
            c1, c2, c3 = st.columns([2, 3, 1])
            with c1:
                st.markdown("**How nervous did you feel?**")
                st.caption("1 = calm, 5 = very nervous")
            with c2:
                rating = st.slider(
                    "Nervousness rating", 1, 5, st.session_state.self_report, key="abstain_slider", label_visibility="collapsed"
                )
                st.session_state.self_report = rating
            with c3:
                if st.button("Save", key="abstain_save", use_container_width=True):
                    st.session_state.self_report_saved = True
                    st.toast("Saved self-report rating.")

        a1, a2 = st.columns(2)
        with a1:
            if st.button("Record again →", type="primary", use_container_width=True):
                st.session_state.analysis = None
                st.session_state.screen = "upload"
                st.rerun()
        with a2:
            st.download_button(
                "Download measurements",
                data=json.dumps({"m2": m2, "m3": m3, "result": result}, indent=2),
                file_name="speech_measurements.json",
                mime="application/json",
                use_container_width=True,
            )

    with tab_timeline:
        segments = m2.get("segments") or []
        if segments:
            st.line_chart(pd.DataFrame(segments))
        elif hr_series is not None and not hr_series.empty:
            st.line_chart(hr_series.set_index("timestamp")["bpm"])
        else:
            st.info("No timeline readings were available for this recording.")

    render_footer()