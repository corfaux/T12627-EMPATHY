import streamlit as st


def render_header(step_label: str) -> None:
    col_brand, col_step, col_toggle = st.columns([4.5, 1.3, 1.4], vertical_alignment="center")
    with col_brand:
        st.html(
            """
            <div class="sf-brand">
              <span class="sf-brand-mark" aria-hidden="true">
                <i style="height:7px;"></i>
                <i style="height:14px;"></i>
                <i style="height:10px;"></i>
                <i style="height:4px;"></i>
              </span>
              <span>Speech Feedback</span>
            </div>
            """
        )
    with col_step:
        st.html(f'<div class="sf-step">{step_label}</div>')
    with col_toggle:
        dark = st.session_state.get("theme", "light") == "dark"
        label = "☼ Light mode" if dark else "◐ Dark mode"
        if st.button(label, key=f"theme_toggle_{step_label}", use_container_width=True):
            st.session_state.theme = "light" if dark else "dark"
            st.rerun()
    st.html('<hr class="sf-header-line" />')


def render_footer() -> None:
    st.html(
        """
        <footer class="sf-footer">
          <span>Speech Feedback</span>
          <span>Private by design · Your files stay on this device</span>
        </footer>
        """
    )