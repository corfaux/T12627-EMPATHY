import streamlit as st


@st.dialog("Before we begin")
def show_consent_dialog() -> None:
    st.html(
        """
        <p class="sf-eyebrow" style="margin-top:0;">YOUR CHOICE</p>
        <p style="color:var(--muted); font-size:13px; margin:0 0 18px;">
          Please review how your practice data will be used.
        </p>
        <div>
          <div class="sf-consent-row">
            <span class="sf-mono" style="font-size:10px; color:var(--line-dark);">01</span>
            <span>We collect your <b>speech audio</b> and, only if you add it, <b>optional heart-rate data</b>.</span>
          </div>
          <div class="sf-consent-row">
            <span class="sf-mono" style="font-size:10px; color:var(--line-dark);">02</span>
            <span>Your data is <b>analyzed on this device</b> and is not shared outside the team.</span>
          </div>
          <div class="sf-consent-row">
            <span class="sf-mono" style="font-size:10px; color:var(--line-dark);">03</span>
            <span>Results are <b>possible indicators</b> to support practice, not a diagnosis.</span>
          </div>
          <div class="sf-consent-row">
            <span class="sf-mono" style="font-size:10px; color:var(--line-dark);">04</span>
            <span>You’re in control. You can stop recording or leave this process at any time.</span>
          </div>
        </div>
        """
    )
    st.write("")
    col_no, col_yes = st.columns(2)
    with col_no:
        if st.button("No thanks", key="consent_decline", use_container_width=True):
            st.session_state.consent = "declined"
            st.rerun()
    with col_yes:
        if st.button("I agree and continue", key="consent_accept", type="primary", use_container_width=True):
            st.session_state.consent = "accepted"
            st.rerun()


def render_declined_banner() -> None:
    st.html(
        """
        <div class="sf-surface-card" style="display:grid; grid-template-columns:38px 1fr; gap:15px;">
          <div class="sf-circle-icon" style="width:34px; height:34px; font-size:16px;">—</div>
          <div>
            <strong style="display:block; margin-bottom:4px; font-size:13px;">That’s completely okay</strong>
            <p style="margin:0; color:var(--muted); font-size:12px;">
              We won’t access or analyze anything. You can return when you’re ready and choose to continue.
            </p>
          </div>
        </div>
        """
    )
    if st.button("Review consent again", key="consent_review_again"):
        st.session_state.consent = "pending"
        st.session_state.consent_opened = False
        st.rerun()