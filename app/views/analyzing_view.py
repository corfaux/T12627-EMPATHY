import streamlit as st

from components.chrome import render_footer, render_header
from services.analyzer import cleanup_temp_paths, run_speech_analysis


def render_analyzing_view() -> None:
    render_header("Step 2 of 2")

    st.html(
        """
        <div style="text-align:center; padding:48px 0 16px;">
          <p class="sf-eyebrow">ANALYSIS IN PROGRESS</p>
          <h1>Analyzing your full recording</h1>
          <p style="color:var(--muted);">Feedback appears when this finishes.</p>
        </div>
        """
    )

    files = st.session_state.get("pending_files") or {}
    audio_path = files.get("audio_path")
    hr_path = files.get("hr_path")
    calib_path = files.get("calib_path")

    if not audio_path:
        st.session_state.error_detail = "No recording was provided."
        st.session_state.screen = "error"
        st.rerun()

    try:
        with st.spinner("Extracting voice, fluency, and heart-rate cues... Please keep this page open."):
            output = run_speech_analysis(audio_path, hr_path=hr_path, calib_path=calib_path)
        st.session_state.analysis = output
        st.session_state.error_detail = None
        indicator = output.get("result", {}).get("indicator", "insufficient_evidence")
        st.session_state.screen = "abstain" if indicator == "insufficient_evidence" else "results"
    except Exception as exc:
        st.session_state.error_detail = str(exc)
        st.session_state.screen = "error"
    finally:
        cleanup_temp_paths(audio_path, hr_path, calib_path)
        st.session_state.pending_files = None

    render_footer()
    st.rerun()