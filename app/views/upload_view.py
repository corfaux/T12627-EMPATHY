from pathlib import Path
import streamlit as st

from components.chrome import render_footer, render_header
from components.consent_modal import render_declined_banner, show_consent_dialog
from services.analyzer import save_uploaded_bytes

PRACTICE_PROMPTS = [
    "Introduce yourself and your project in one minute",
    "Explain the main problem your project addresses and why it matters",
    "Describe one key design decision you made and what you learned",
]


def render_upload_view() -> None:
    render_header("Step 1 of 2")

    st.html(
        """
        <p class="sf-eyebrow">NEW ANALYSIS</p>
        <h1 style="margin-bottom:8px;">Get feedback on your practice speech</h1>
        <p style="color:var(--muted); font-size:15px; margin-bottom:24px;">
          Practice your speech and get supportive feedback on your delivery.
        </p>
        """
    )

    consent = st.session_state.consent
    if consent == "pending":
        if not st.session_state.get("consent_opened", False):
            st.session_state.consent_opened = True
            show_consent_dialog()
        if st.button("Review privacy & consent notice", key="open_consent_btn"):
            show_consent_dialog()
    elif consent == "declined":
        render_declined_banner()

    disabled = consent != "accepted"

    st.html(
        '<p style="font-size:12px; font-weight:650; margin:16px 0 8px;">'
        'Speech recording <span style="color:var(--muted); font-size:10px; margin-left:8px; text-transform:uppercase;">Required</span>'
        "</p>"
    )

    mode = st.radio(
        "Speech recording method",
        options=["record", "file"],
        index=None,
        key="upload_mode_radio",
        format_func=lambda m: (
            "**Record now**\n\nRecord your speech in the app"
            if m == "record"
            else "**Upload a file**\n\nMP3, WAV, MP4 or MOV, up to 500 MB"
        ),
        disabled=disabled,
        label_visibility="collapsed",
    )

    audio_bytes: bytes | None = None
    audio_suffix = ".wav"
    hr_file = None

    st.write("")
    if mode is None:
        st.html(
            """
            <div style="display:grid; min-height:88px; place-items:center; border:1px dashed var(--line); color:var(--muted); font-size:12px;">
              Choose how you’d like to add your practice speech.
            </div>
            """
        )
    elif mode == "record":
        with st.container(border=True):
            idx = st.session_state.prompt_idx % len(PRACTICE_PROMPTS)
            p_col, btn_col = st.columns([5, 1.2], vertical_alignment="center")
            with p_col:
                st.html(
                    f'<div class="sf-prompt-bar" style="margin-bottom:0;">'
                    f"<b>Practice prompt:</b> {PRACTICE_PROMPTS[idx]}"
                    f"</div>"
                )
            with btn_col:
                if st.button("New prompt", key="new_prompt_btn", disabled=disabled, use_container_width=True):
                    st.session_state.prompt_idx += 1
                    st.rerun()

            st.write("")
            recorded = st.audio_input("Aim for at least 30 seconds", key="speech_audio_input", disabled=disabled)
            if recorded is not None:
                audio_bytes = recorded.getvalue()
                audio_suffix = ".wav"

            st.html(
                '<p style="margin:12px 0 0; padding-top:10px; border-top:1px solid var(--line); '
                'color:var(--muted); font-size:11px; text-align:center;">'
                "Heart-rate files can only be added to uploaded recordings"
                "</p>"
            )
    else:
        uploaded = st.file_uploader(
            "Choose a speech file",
            type=["mp3", "wav", "mp4", "mov"],
            key="speech_file_uploader",
            disabled=disabled,
        )
        if uploaded is not None:
            audio_bytes = uploaded.getvalue()
            audio_suffix = Path(uploaded.name).suffix or ".wav"

        hr_file = st.file_uploader(
            "Smartwatch heart-rate file (optional)",
            type=["csv", "xlsx", "xls"],
            help="CSV or exported health data",
            key="hr_file_uploader",
            disabled=disabled,
        )

    calib_file = st.file_uploader(
        "Calibration clip, 30–60 seconds of relaxed speaking (optional)",
        type=["mp3", "wav", "mp4", "mov"],
        help="A relaxed sample helps us compare this speech with your usual delivery.",
        key="calib_file_uploader",
        disabled=disabled,
    )

    st.write("")
    c_note, c_btn = st.columns([3, 1.2], vertical_alignment="center")
    c_note.caption("* Required fields")

    ready = (consent == "accepted") and (audio_bytes is not None)
    if c_btn.button("Analyze my speech →", key="analyze_btn", type="primary", disabled=not ready, use_container_width=True):
        audio_path = save_uploaded_bytes(audio_bytes, audio_suffix)
        hr_path = save_uploaded_bytes(hr_file.getvalue(), Path(hr_file.name).suffix or ".csv") if hr_file else None
        calib_path = (
            save_uploaded_bytes(calib_file.getvalue(), Path(calib_file.name).suffix or ".wav")
            if calib_file
            else None
        )
        st.session_state.pending_files = {
            "audio_path": audio_path,
            "hr_path": hr_path,
            "calib_path": calib_path,
        }
        st.session_state.screen = "analyzing"
        st.rerun()

    render_footer()