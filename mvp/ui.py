"""Streamlit helpers that all pages use."""
import logging
from html import escape
from pathlib import Path

import streamlit as st

from mvp.config import settings
from mvp.graph import ReviewWorkflow, load_cases, redact_case
from mvp.letters import is_upload
from mvp.pii import PLACEHOLDER_RE
from mvp.views import (NO_TRANSLATION, TRANSLATION_NOTE, chip_html, friendly_error,
                       project_states, upload_states)

log = logging.getLogger(__name__)

STATUS_SPINNER_CSS = Path(__file__).with_name("static") / "status_spinner.css"


def inject_base_css():
    """Replace Streamlit's running-man status icon with a plain spinner. This is the one
    exception to the rule against CSS on Streamlit's own elements (see CLAUDE.md): it uses
    the icon's data-testid. If an upgrade renames it, the default icon simply returns.
    st.html puts the contents of a .css file in a style tag and takes no space."""
    st.html(STATUS_SPINNER_CSS)


@st.cache_resource(show_spinner="Opening the decision log...", max_entries=1,
                   on_release=lambda workflow: workflow.close())
def get_workflow():
    """One workflow for all browser sessions, so they share the budget, circuit breaker and
    lock. Decisions that were not saved before a crash are saved now."""
    workflow = ReviewWorkflow(settings())
    try:
        workflow.finish_recording()
    except Exception as error:
        # The project stays pending, and assessing the portfolio tries again.
        log.warning("Unsaved decision could not be recorded: error=%s", type(error).__name__)
    return workflow


def get_cases():
    return load_cases(get_workflow().config)


@st.cache_resource(show_spinner="Loading the original names...", max_entries=40)
def get_pseudonymiser(project_id):
    """The placeholder mapping of a project. It is built again from the source file and
    kept only in memory."""
    case = get_cases()[project_id]
    return redact_case(get_workflow().config, case["project"], case["documents"])[1]


def remember_letter(run_id, letter):
    """Keep an uploaded letter in this browser session only, so the reviewer can see its
    original names. It is never written to disk and is gone when the session ends."""
    st.session_state.setdefault("uploaded_letters", {})[run_id] = letter


def uploaded_letter(run_id):
    return st.session_state.get("uploaded_letters", {}).get(run_id)


def upload_pseudonymiser(run_id, project_id):
    """The placeholder mapping of a run with an uploaded letter, if the letter is still in
    this session. The same input gives the same placeholders as in the run."""
    letter = uploaded_letter(run_id)
    if letter is None:
        return None
    cache = st.session_state.setdefault("upload_pseudonymisers", {})
    if run_id not in cache:
        case = get_cases()[project_id]
        cache[run_id] = redact_case(get_workflow().config, case["project"],
                                    case["documents"] + [letter])[1]
    return cache[run_id]


def original_text(project_id, text, run_id=None):
    """Put the original values back into a quote or rationale, for the reviewer only. For a
    run with an uploaded letter that is no longer in this session, names that appear only
    in the letter stay as placeholders."""
    if not text or not PLACEHOLDER_RE.search(text):
        return text
    pseudonymiser = ((upload_pseudonymiser(run_id, project_id) if is_upload(run_id) else None)
                     or get_pseudonymiser(project_id))
    return pseudonymiser.restore(text) if pseudonymiser else text


def get_states():
    workflow = get_workflow()
    return project_states(get_cases(), workflow.runs(), workflow.store.all())


def get_upload_states():
    workflow = get_workflow()
    return upload_states(get_cases(), workflow.runs(), workflow.store.all())


def show_error(error):
    """Show a plain message and log only the type of error, not its text."""
    log.error("UI error: error=%s", type(error).__name__)
    st.error(friendly_error(error), icon=":material/error:")


def show_chip(status, rejected=False):
    st.html(chip_html(status, rejected))


def show_text(text, language="en", width="stretch"):
    """Show untrusted text. Markdown and HTML in the text have no effect."""
    st.html(f'<p lang="{escape(language, quote=True)}" '
            f'style="white-space:pre-wrap;margin:0">{escape(str(text))}</p>', width=width)


def show_translation(text):
    """Show the English translation with its note, or say that there is none."""
    if text and text != NO_TRANSLATION:
        st.caption(TRANSLATION_NOTE)
        show_text(text)
    else:
        show_text(NO_TRANSLATION)
