import streamlit as st
from components.chrome import render_footer, render_header


def render_error_view() -> None:
    render_header("Analysis stopped")

    st.html(
        """
        <div style="max-width:620px; margin:32px auto 16px; text-align:center;">
          <div class="sf-circle-icon" style="margin:0 auto 20px; border:2px solid var(--ink);">!</div>
          <p class="sf-eyebrow">WE HIT A PROBLEM</p>
          <h1>We couldn’t analyze this file</h1>
          <p style="color:var(--muted);">
            Your file is safe. Nothing was saved or shared, and you can try again with another recording.
          </p>
        </div>

        <div class="sf-cause-box" style="max-width:620px; margin:20px auto 24px;">
          <p style="margin:0 0 12px; font-size:11px; font-weight:700; letter-spacing:0.08em; text-transform:uppercase;">
            What might have happened
          </p>
          <div class="sf-cause-row"><span class="sf-mono" style="margin-right:14px; color:var(--line-dark);">01</span> The file format may not be supported</div>
          <div class="sf-cause-row"><span class="sf-mono" style="margin-right:14px; color:var(--line-dark);">02</span> The upload may be incomplete or damaged</div>
          <div class="sf-cause-row"><span class="sf-mono" style="margin-right:14px; color:var(--line-dark);">03</span> The audio track may be missing</div>
        </div>
        """
    )

    _, center, _ = st.columns([1.2, 2, 1.2])
    with center:
        if st.session_state.get("error_detail"):
            with st.expander("Technical details"):
                st.code(st.session_state.error_detail)

        if st.button("Try another file →", type="primary", use_container_width=True):
            st.session_state.error_detail = None
            st.session_state.screen = "upload"
            st.rerun()

        st.html(
            '<p style="text-align:center; color:var(--muted); font-size:11px; margin-top:14px;">'
            "If this keeps happening, ask your instructor or support team for help."
            "</p>"
        )

    render_footer()