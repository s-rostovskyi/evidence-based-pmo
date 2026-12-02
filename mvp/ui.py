"""Streamlit helpers that all pages use."""
import logging
from html import escape

import streamlit as st

from mvp.config import settings
from mvp.graph import ReviewWorkflow, load_cases
from mvp.views import (NO_TRANSLATION, TRANSLATION_NOTE, chip_html, friendly_error,
                       project_states)

log = logging.getLogger(__name__)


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


def get_states():
    workflow = get_workflow()
    return project_states(get_cases(), workflow.runs(), workflow.store.all())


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
