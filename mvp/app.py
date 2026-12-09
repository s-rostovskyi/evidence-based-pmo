"""The project manager's app. Run from the repository root: streamlit run mvp/app.py"""
import sys
from pathlib import Path

# streamlit run adds only the mvp folder to the import path, but the app needs its parent.
ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import streamlit as st  # noqa: E402

# A local tab icon: a Material icon here would be fetched from Google's servers.
STATIC = Path(__file__).with_name("static")
st.set_page_config(page_title="Evidence-Based PMO", page_icon=str(STATIC / "favicon.png"),
                   layout="wide")
# Above the page navigation; the icon is shown when the sidebar is collapsed.
st.logo(str(STATIC / "logo_wordmark.png"), size="large",
        icon_image=str(STATIC / "logo_icon.png"))

# The first start can take more than 30 seconds, so show a message while the imports load.
with st.spinner("Starting the app. The first start can take a minute..."):
    from mvp.config import settings
    from mvp.llm import OFFLINE_BANNER
    from mvp.ui import inject_base_css, show_error

# Runs on every page and every rerun. It cannot come before the imports above: mvp.ui loads
# the whole workflow, and the startup message must show while that happens.
inject_base_css()

page = st.navigation([
    st.Page("app_pages/portfolio.py", title="Portfolio", icon=":material/table_chart:",
            default=True, help="Compare reported and evidence statuses, and create drafts."),
    st.Page("app_pages/review.py", title="Project review", icon=":material/rate_review:",
            help="Check the source of a draft, then approve or reject it."),
    st.Page("app_pages/new_letter.py", title="Check a new letter",
            icon=":material/upload_file:",
            help="Check one project with a new grid operator letter that you paste or upload."),
    st.Page("app_pages/ceo_report.py", title="CEO report", icon=":material/summarize:",
            help="View and download the approved statuses."),
    st.Page("app_pages/decision_log.py", title="Decision log", icon=":material/history:",
            help="Filter and download all recorded decisions."),
    st.Page("app_pages/about.py", title="About", icon=":material/info:",
            help="What the system does, what it does not do, and who decides."),
])

with st.sidebar:
    # The logo above the navigation shows the product name.
    st.caption("Portfolio status with cited evidence")
    st.caption("Synthetic data. The AI drafts and cites; a person decides.")

try:
    if settings().project_split:
        split = {"dev": "development"}.get(settings().project_split,
                                          settings().project_split)
        st.sidebar.caption(f"Showing the {split} projects only.")
    # The title comes first; the offline banner is under it, not the loudest thing on top.
    st.title(page.title, anchor=False)  # no "Link to heading" tab stop
    if settings().llm_backend == "offline":
        st.warning(OFFLINE_BANNER, icon=":material/warning:")
    page.run()
except Exception as error:
    show_error(error)
