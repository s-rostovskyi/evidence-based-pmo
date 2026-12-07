"""Check a new letter: run the workflow on one project plus a pasted or uploaded letter.

The letter is untrusted text. It is shown only as plain text and goes through the same
redaction, retrieval, extraction and rules as every other document. It is never written
to the data files. The draft opens on the Project review page.
"""
import streamlit as st

from mvp.letters import (FILE_TYPES, GRID, LANGUAGES, MAX_BYTES, MAX_CHARS, LetterError,
                         make_letter, read_upload)
from mvp.ui import get_cases, get_workflow, remember_letter, show_error, show_text

workflow = get_workflow()
cases = get_cases()
LANGUAGE_NAMES = {"de": "German", "en": "English"}

# The form on the left, the short explanation beside it.
form_column, note_column = st.columns([2, 1], gap="large")
with note_column:
    st.write("Check one project against a new grid operator letter. The letter is used for "
             "this check only: it is not saved, and the result does not change the portfolio "
             "status or the CEO report.")
    st.caption("Use synthetic letters only; samples are in `mvp/samples/`. In a pilot, "
               "letters would come from the project mailbox.")

with form_column:
    project_id = st.selectbox(
        "Project", sorted(cases), index=None, key="letter_project",
        format_func=lambda p: f"{cases[p]['project']['project_name']} ({p})",
        placeholder="Choose a project to check")

    source = st.radio("How to add the letter", ["Paste text", "Upload a file"], horizontal=True,
                      key="letter_source")
    text, found_date, file_key = "", None, "paste"
    if source == "Paste text":
        text = st.text_area("Letter text", height=240, key="letter_text",
                            help=f"Plain text, up to {MAX_CHARS:,} characters.")
    else:
        file = st.file_uploader(
            "File (.txt, .eml or a PDF with a text layer)", type=list(FILE_TYPES),
            key="letter_file", max_upload_size=MAX_BYTES // 1_000_000,
            help="Scanned PDFs cannot be read. Paste the text instead.")
        if file is not None:
            file_key = file.file_id
            try:
                text, found_date = read_upload(file.name, file.getvalue())
            except LetterError as error:
                show_error(error)
            else:
                with st.expander("Text read from the file", expanded=False):
                    show_text(text, "de")

    today = workflow.now().date()
    grid_mails = sorted((d for d in cases[project_id]["documents"] if d["type"] == GRID),
                        key=lambda d: d["date"]) if project_id else []
    with st.container(horizontal=True):
        letter_date = st.date_input("Letter date", value=min(found_date or today, today),
                                    max_value=today, key=f"letter_date_{file_key}",
                                    format="YYYY-MM-DD")
        language = st.radio("Language", LANGUAGES, format_func=LANGUAGE_NAMES.get,
                            horizontal=True, key="letter_language")
    organisation = st.text_input(
        "Sender (grid operator)", key=f"letter_org_{project_id}",
        value=grid_mails[-1].get("organisation", "") if grid_mails else "",
        help="Kept as written: organisation names are not replaced, only people's names and "
             "contact details.")
    synthetic = st.checkbox("This letter is synthetic and contains no real personal data.",
                            key="letter_synthetic")

    if st.button("Check letter", type="primary", icon=":material/fact_check:",
                 key="check_letter", disabled=project_id is None,
                 help="Opens the draft on the Project review page."):
        if not synthetic:
            st.error("Only synthetic letters can be checked. Confirm that the letter is "
                     "synthetic, then select Check letter.", icon=":material/error:")
            st.stop()
        try:
            letter = make_letter(text, letter_date, language, organisation, workflow.now())
            with st.spinner("Checking the letter..."):
                run = workflow.check_letter(project_id, letter)
        except Exception as error:
            show_error(error)
            st.stop()
        remember_letter(run.run_id, letter)
        st.session_state.review_select = run.run_id
        st.switch_page("app_pages/review.py")
