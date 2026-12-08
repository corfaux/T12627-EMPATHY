import sys
from pathlib import Path
import streamlit as st

# Ensure app/ local imports resolve regardless of working directory
APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from styles.theme import inject_theme
from views.abstain_view import render_abstain_view
from views.analyzing_view import render_analyzing_view
from views.error_view import render_error_view
from views.results_view import render_results_view
from views.upload_view import render_upload_view

st.set_page_config(page_title="Speech Feedback", layout="wide")

DEFAULTS = {
    "screen": "upload",
    "theme": "light",
    "consent": "pending",
    "upload_mode": "choice",
    "prompt_idx": 0,
    "pending_files": None,
    "analysis": None,
    "error_detail": None,
    "self_report": 3,
    "self_report_saved": False,
    "key_points_checked": [True, True, False, False],
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

inject_theme(st.session_state.theme == "dark")

ROUTES = {
    "upload": render_upload_view,
    "analyzing": render_analyzing_view,
    "results": render_results_view,
    "abstain": render_abstain_view,
    "error": render_error_view,
}
ROUTES[st.session_state.screen]()