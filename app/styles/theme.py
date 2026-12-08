from pathlib import Path
import streamlit as st

STYLES_DIR = Path(__file__).resolve().parent

DARK_OVERRIDE = """
:root {
  --ink: #f2f3f4;
  --muted: #aeb3b8;
  --line: #4b5056;
  --line-dark: #747a81;
  --paper: #181a1d;
  --surface: #24272b;
  --surface-2: #30343a;
  --accent: #4f7ff0;
  --canvas: #0f1113;
  --shadow: rgba(0, 0, 0, 0.32);
}
"""


def inject_theme(dark: bool) -> None:
    css_parts = [
        (STYLES_DIR / name).read_text(encoding="utf-8")
        for name in ("base.css", "widgets.css", "components.css")
    ]
    if dark:
        css_parts.append(DARK_OVERRIDE)
    st.markdown(f"<style>\n{''.join(css_parts)}\n</style>", unsafe_allow_html=True)