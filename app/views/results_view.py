import json
import pandas as pd
import streamlit as st

from speech_feedback.config import load_thresholds
from components.chrome import render_footer, render_header
from components.metric_card import render_metric_cards

DEFAULT_KEY_POINTS = [
    "Introduce the project and explain the problem it addresses.",
    "Describe how the research shaped your approach.",
    "Explain the main design decision and why you made it.",
    "Close with what you learned and what you would improve next.",
]

INDICATOR_PIN = {"low": "18%", "moderate": "53%", "high": "84%"}


def _reset_session() -> None:
    st.session_state.analysis = None
    st.session_state.self_report_saved = False
    st.session_state.screen = "upload"
    st.rerun()


def render_results_view() -> None:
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
        <p style="color:var(--muted); margin-bottom:20px;">Here’s what we noticed in this recording.</p>
        """
    )

    tab_overview, tab_transcript, tab_timeline = st.tabs(
        ["Overview", "Transcript & key points", "Recording timeline"]
    )

    with tab_overview:
        indicator = result.get("indicator", "moderate")
        pin_left = INDICATOR_PIN.get(indicator, "53%")
        st.html(
            f"""
            <div class="sf-surface-card sf-indicator-grid">
              <div class="sf-circle-icon">—</div>
              <div>
                <p style="margin:0 0 4px; color:var(--muted); font-size:12px;">Possible indicator of nervousness</p>
                <h2 style="margin:0 0 4px;">{indicator.capitalize()}</h2>
                <small class="sf-muted-small">This is a possible indicator, not a diagnosis.</small>
              </div>
              <div class="sf-scale">
                <span>Lower</span>
                <div class="sf-scale-bar"><i class="sf-scale-pin" style="left:{pin_left};"></i></div>
                <span>Higher</span>
              </div>
            </div>
            """
        )

        feedback = result.get("feedback", [])[:2]
        st.html(
            f"""
            <p class="sf-eyebrow">START HERE</p>
            <h2 style="margin:0 0 12px;">Priority feedback</h2>
            """
        )
        if not feedback:
            st.info("No elevated or reduced cues triggered feedback comments for this recording.")
        else:
            f_cols = st.columns(len(feedback))
            for idx, (col, item) in enumerate(zip(f_cols, feedback), start=1):
                with col:
                    cue_html = f'<small style="color:var(--muted); font-size:10px;"><b style="color:var(--ink); margin-right:6px;">CUE</b>{item["cue"]}</small>' if item.get("cue") else ""
                    st.html(
                        f"""
                        <div class="sf-feedback-card">
                          <span class="sf-mono" style="color:var(--line-dark); font-size:12px;">0{idx}</span>
                          <div>
                            <p style="margin:0 0 12px; font-size:13px; line-height:1.55;">{item.get("text", "")}</p>
                            {cue_html}
                          </div>
                        </div>
                        """
                    )
                    st.html('<div style="margin-top:24px;"><p class="sf-eyebrow">DETAIL</p><h2 style="margin:0 0 12px;">What we measured</h2></div>')
        render_metric_cards(m2, m3, thresholds, include_hr=True)

        hr = m2.get("heart_rate", {})
        if hr.get("available"):
            st.subheader("Heart rate over your recording")
            st.caption(f"Shown because you added smartwatch data · Avg. {hr.get('mean_bpm', 0):.0f} bpm")
            if hr_series is not None and not hr_series.empty:
                st.line_chart(hr_series.set_index("timestamp")["bpm"])

        with st.expander("Compared with your calibration clip — see how this speech compares with your relaxed speaking sample"):
            st.write("Calibration comparison values appear here when a baseline clip is provided to M4.")

        with st.container(border=True):
            c1, c2, c3 = st.columns([2, 3, 1])
            with c1:
                st.markdown("**How nervous did you feel?**")
                st.caption("1 = calm, 5 = very nervous")
            with c2:
                rating = st.slider(
                    "Nervousness rating", 1, 5, st.session_state.self_report, label_visibility="collapsed"
                )
                if rating != st.session_state.self_report:
                    st.session_state.self_report = rating
                    st.session_state.self_report_saved = False
            with c3:
                btn_label = "Saved" if st.session_state.self_report_saved else "Save"
                if st.button(btn_label, use_container_width=True):
                    st.session_state.self_report_saved = True
                    st.rerun()

        a1, a2 = st.columns([1, 1])
        with a1:
            if st.button("Practice again", use_container_width=True):
                _reset_session()
        with a2:
            export_payload = {
                "m2": m2,
                "m3": m3,
                "result": result,
                "self_report_rating": st.session_state.self_report,
            }
            st.download_button(
                "Download my results ↓",
                data=json.dumps(export_payload, indent=2),
                file_name="speech_feedback_results.json",
                mime="application/json",
                type="primary",
                use_container_width=True,
            )

    with tab_transcript:
        st.html('<p class="sf-eyebrow">YOUR WORDS</p><h2>Transcript</h2>')
        transcript_text = m3.get("transcript", "").strip()
        if transcript_text:
            st.text_area("Generated transcript", value=transcript_text, height=220)
        else:
            st.info("Transcript text will appear here once M3 speech-to-text is implemented.")
        st.caption("ℹ Automatic transcripts may contain mistakes. Review the text before using it.")

        st.divider()
        st.html('<p class="sf-eyebrow">CONTENT REVIEW</p><h2>Key points</h2>')
        checked = st.session_state.key_points_checked
        for i, point in enumerate(DEFAULT_KEY_POINTS):
            checked[i] = st.checkbox(point, value=checked[i], key=f"kp_{i}")
        st.caption(f"{sum(checked)} of {len(DEFAULT_KEY_POINTS)} covered")

        if transcript_text:
            st.download_button(
                "Download transcript",
                data=transcript_text,
                file_name="transcript.txt",
                mime="text/plain",
            )

    with tab_timeline:
        st.html('<p class="sf-eyebrow">RECORDING TIMELINE</p><h2>Delivery cues across your speech</h2>')
        segments = m2.get("segments") or []
        if segments:
            st.line_chart(pd.DataFrame(segments))
        elif hr_series is not None and not hr_series.empty:
            st.line_chart(hr_series.set_index("timestamp")["bpm"])
        else:
            st.info("Per-segment acoustic timeline or heart-rate readings will appear here when available.")

    render_footer()