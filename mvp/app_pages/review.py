"""Project review: check the source, then approve or reject the draft."""
import streamlit as st

from mvp.graph import NO_MODEL
from mvp.letters import is_upload
from mvp.rules import TRUSTED_SOURCE_TYPES
from mvp.ui import (get_cases, get_states, get_upload_states, get_workflow, original_text,
                    show_text, show_translation, uploaded_letter)
from mvp.views import (NO_TRANSLATION, REVIEW_LABELS, document_html, document_meta_html,
                       draft_option_text, facts_html, friendly_error, gap_block_html,
                       minute_text, missing_evidence, provisional_facts, review_title_html,
                       what_the_llm_saw)

workflow = get_workflow()
LANGUAGE_NAMES = {"de": "German", "en": "English"}


def submit(decision, run_id, run_at, comment_key, reviewer_key):
    """Runs before the page is built again. run_at comes from the draft that was on screen,
    so a decision cannot apply to a newer draft."""
    comment, reviewer = st.session_state[comment_key], st.session_state[reviewer_key]
    st.session_state.reviewer_name = reviewer
    st.session_state.pop("review_error", None)
    try:
        run = workflow.submit_review(run_id, decision, comment, reviewer, run_at)
    except Exception as error:
        # Shown under the buttons, where the reviewer is looking.
        st.session_state.review_error = (run_id, friendly_error(error))
        return
    name = run.values["project"]["project_name"]
    if decision == "reject":
        message = f"{name}: draft rejected. The comment is in the decision log."
    elif is_upload(run_id):
        message = (f"{name}: status approved. It is in the decision log; drafts from an "
                   "uploaded letter do not change the CEO report.")
    else:
        message = f"{name}: status approved and added to the CEO report."
    if "CSV export failed" in run.values.get("errors", []):
        message += " The decision is saved, but the CSV file could not be updated."
    st.session_state.review_message = ("success", message)


message = st.session_state.pop("review_message", None)
if message:
    st.success(message[1], icon=":material/check_circle:")


def show_review_error(for_run_id):
    """Show the error of the last decision while it applies to this draft. It is cleared
    when the comment or the name changes (clear_review_error) or a decision is recorded, so
    it never stays under a corrected form."""
    error = st.session_state.get("review_error")
    if error and error[0] == for_run_id:
        st.error(error[1], icon=":material/error:")
    elif error:
        st.session_state.pop("review_error")  # it was for another draft


def clear_review_error(reviewer_key=None):
    """on_change of the comment and name fields. The name is remembered for this session."""
    st.session_state.pop("review_error", None)
    if reviewer_key:
        st.session_state.reviewer_name = st.session_state[reviewer_key]


assessed = {item["run_id"]: item for item in get_states() if item["draft"]}
# Drafts made with an uploaded letter come after the projects, newest first.
assessed.update({item["run_id"]: item for item in get_upload_states()})
if not assessed:
    st.info("There are no drafts yet. Open the Portfolio page and select Assess portfolio.",
            icon=":material/info:")
    st.stop()


# The Check a new letter page and "Open evidence" on the Portfolio page open a draft here.
selected = st.session_state.pop("review_select", None)
if selected in assessed:
    st.session_state.review_project = selected

# No project is selected at first, because selecting one starts the review time.
options = sorted(r for r in assessed if not is_upload(r)) + [r for r in assessed if is_upload(r)]
run_id = st.selectbox(
    "Project", options, index=None,
    format_func=lambda run_id: draft_option_text(assessed[run_id]),
    placeholder="Choose a project to review", key="review_project")
if run_id is None:
    st.stop()

item = assessed[run_id]
project, draft, state = item["project"], item["draft"], item["state"]
upload = is_upload(run_id)
run = workflow.get(run_id)
if run and run.is_open:
    run = workflow.open_review(run_id)
    draft = run.values["status"]


def restore(text):
    return original_text(project["project_id"], text, run_id)

# --- Head ---

st.html(review_title_html(project, REVIEW_LABELS[state]))
# One offline notice: in offline mode the banner under the page title says it already. In
# live mode, a draft that was made offline still gets its own notice.
if item["model"] == NO_MODEL["offline"] and workflow.config.llm_backend != "offline":
    st.warning("This draft was made in offline test mode, without an AI model.",
               icon=":material/warning:")
if upload:
    st.info("This draft also used an uploaded letter. It is a separate check and does "
            "not change the portfolio status or the CEO report.", icon=":material/upload_file:")

# Evidence on the left; the gap and the decision on the right, where the eye ends.
evidence_column, decision_column = st.columns([3, 2], gap="large")

with evidence_column:
    # Report first, then evidence: the same order as the gap block on the right.
    st.html(facts_html({"Planned date (report)": project["planned_commissioning_date"],
                        "Expected date (evidence)": draft["expected_date"] or "Unknown",
                        "Deadline (synthetic)": project["deadline"]}))

    # The draft was made from redacted text. The reviewer sees the original names.
    documents = get_cases()[project["project_id"]]["documents"]
    letter_note = ""
    if upload:
        letter = uploaded_letter(run_id)
        if letter is None and run:
            # The original letter is not stored. Show the redacted text from the checkpoint.
            letter = next((dict(d, text=restore(d["text"])) for d in run.values["documents"]
                           if d["source_id"] == run_id.split(":", 1)[1]), None)
            letter_note = (" The uploaded letter is not stored, so names that appear only in "
                           "the letter are shown as placeholders.")
        elif letter is None:
            letter_note = " The uploaded letter is not stored and is no longer available."
        documents = documents + ([letter] if letter else [])

    # A provisional date after the deadline: the draft stays NO_EVIDENCE, but the reviewer
    # sees the letter, both sentences and the days after the deadline. Drafts saved before
    # this field existed have no such key.
    provisional = draft.get("provisional")
    cited_letter = provisional and next(
        (d for d in documents if d["source_id"] == provisional["source_id"]), None)

    st.markdown("**Why this status**")
    if provisional:
        texts = provisional_facts(provisional)
        language = cited_letter.get("language", "de") if cited_letter else "de"
        with st.container(border=True):
            st.markdown(f"**{texts['title']}**")
            show_text(texts["explanation"])
            st.html(facts_html(texts["facts"]))
            show_text(texts["consequence"])
            st.caption("Date sentence (original)")
            show_text(restore(provisional["quote"]), language)
            show_translation(restore(provisional["quote_en"]))
            st.caption("Why it is not confirmed (original wording)")
            show_text(restore(provisional["qualifier"]), language)
            show_text(texts["next_step"])
    elif draft["evidence_status"] == "NO_EVIDENCE":
        show_text(missing_evidence(draft["rationale"], item["model"]))
    else:
        show_text(restore(draft["rationale"]))

    source = next((d for d in documents if d["source_id"] == draft["source_id"]), None)
    quote = restore(draft["quote"])

    if quote:
        st.markdown("**Quote**")
        language = source.get("language", "en") if source else "en"
        translation = restore(draft["quote_en"])
        translated = bool(translation) and translation != NO_TRANSLATION
        # Without a translation, say so in the caption instead of a separate line of text.
        st.caption("Original quote" if translated or language == "en"
                   else f"Original quote ({LANGUAGE_NAMES.get(language, language)}, "
                        "no English translation)")
        show_text(quote, language)
        if translated:
            show_translation(translation)

    def show_document(document, quote=None, status=None):
        html, found = document_html(document["text"], quote, status)
        with st.container(border=True):
            st.html(document_meta_html(document))
            st.html(html)
        return found

    st.markdown("**Source document**")
    st.caption("Names are shown as in the source file. "
               + (what_the_llm_saw(run.values["pii_summary"], run.values["run"]["backend"])
                  if run else "What the AI model saw is no longer available for this run.")
               + letter_note)
    if provisional and cited_letter:
        st.caption("Not accepted as evidence: the grid operator says this date is not "
                   "confirmed.")
        if not show_document(cited_letter, [restore(provisional["quote"]),
                                            restore(provisional["qualifier"])], "NO_EVIDENCE"):
            st.warning("A sentence is not in this document, so it is not highlighted. The "
                       "document may have changed since the draft.",
                       icon=":material/warning:")
    elif provisional:
        st.info("The letter with the provisional date is no longer available. Check the "
                "grid operator e-mails below.", icon=":material/info:")
    elif source is None:
        st.info("No source was accepted for this draft. Check the grid operator e-mails below.",
                icon=":material/info:")
    elif not show_document(source, quote, draft["evidence_status"]):
        st.warning("The quote is not in this document, so nothing is highlighted. The "
                   "document may have changed since the draft.", icon=":material/warning:")

    others = sorted((d for d in documents
                     if d is not source and d is not cited_letter
                     and d["type"] in TRUSTED_SOURCE_TYPES),
                    key=lambda d: d["date"], reverse=True)
    with st.expander(f"Other grid operator e-mails, newest first ({len(others)})",
                     expanded=source is None and not cited_letter):
        st.caption("Check if a newer e-mail changes the date.")
        for document in others:
            show_document(document)

with decision_column:
    st.html(gap_block_html(project, draft["evidence_status"], state == "rejected",
                           draft["buffer_days"]))
    st.markdown("**Your decision**")
    if provisional:
        st.caption(provisional_facts(provisional)["decision_note"])
    record = workflow.store.get(run_id)
    form_shown = False
    if record:
        show_text(f"{REVIEW_LABELS[state]} on {minute_text(record['decided_at'])} UTC by "
                  f"{record['reviewer']}")
        if record["comment"]:
            show_text(f"Comment: {record['comment']}")
    elif not (run and run.is_open):
        st.warning("The decision has not been saved yet. Open the Portfolio page and select "
                   "Assess portfolio to try again.", icon=":material/warning:")
    else:
        # Not an st.form: the fields rerun the page when they change, so an error is
        # cleared as soon as the missing field is filled. The keys include run_at, so a
        # comment is never carried over to a newer draft.
        form_shown = True
        run_at = run.values["run"]["run_at"]
        keys = {name: f"{name}_{run_id}_{run_at}"
                for name in ("comment", "reviewer", "approve", "reject")}
        with st.container(border=True):
            needed = "" if draft["evidence_status"] == "RED" else " to reject"
            st.text_area(f"Comment (required{needed})", key=keys["comment"],
                         on_change=clear_review_error)
            st.text_input("Your name (required)", key=keys["reviewer"],
                          value=st.session_state.get("reviewer_name", ""),
                          on_change=clear_review_error, args=(keys["reviewer"],),
                          help="The name is saved with the decision. There is no sign-in yet.")
            with st.container(horizontal=True):
                for decision, icon in (("approve", "check"), ("reject", "close")):
                    st.button(
                        decision.capitalize(), key=keys[decision], icon=f":material/{icon}:",
                        type="primary" if decision == "approve" else "secondary",
                        on_click=submit, args=(decision, run_id, run_at, keys["comment"],
                                               keys["reviewer"]))
            show_review_error(run_id)
    if not form_shown:
        # An error for a draft whose form is not shown, for example because a decision
        # was recorded in the meantime. Shown once.
        show_review_error(run_id)
        st.session_state.pop("review_error", None)
