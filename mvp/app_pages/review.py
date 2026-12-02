"""Project review: check the source, then approve or reject the draft."""
import streamlit as st

from mvp.graph import NO_MODEL
from mvp.rules import TRUSTED_SOURCE_TYPES
from mvp.ui import (get_cases, get_states, get_workflow, original_text, show_chip,
                    show_error, show_text, show_translation)
from mvp.views import (NEEDS_APPROVAL, REVIEW_LABELS, buffer_text, document_html,
                       friendly_error, missing_evidence, status_label, what_the_llm_saw)

workflow = get_workflow()


def submit(decision, run_id, run_at, comment_key, reviewer_key):
    """Runs before the page is built again. run_at comes from the draft that was on screen,
    so a decision cannot apply to a newer draft."""
    comment, reviewer = st.session_state[comment_key], st.session_state[reviewer_key]
    st.session_state.reviewer_name = reviewer
    try:
        run = workflow.submit_review(run_id, decision, comment, reviewer, run_at)
    except Exception as error:
        st.session_state.review_message = ("error", friendly_error(error))
        return
    done = "approved" if decision == "approve" else "rejected"
    message = f"The draft for {run.values['project']['project_name']} was {done}."
    if "CSV export failed" in run.values.get("errors", []):
        message += " The decision is saved, but the CSV file could not be updated."
    st.session_state.review_message = ("success", message)


message = st.session_state.pop("review_message", None)
if message:
    kind, text = message
    if kind == "success":
        st.success(text, icon=":material/check_circle:")
    else:
        st.error(text, icon=":material/error:")

assessed = {item["run_id"]: item for item in get_states() if item["draft"]}
if not assessed:
    st.info("There are no drafts yet. Open the Portfolio page and select Assess portfolio.")
    st.stop()


def option_text(run_id):
    # No status here: the browser does not update the text of the selected option, so a
    # rejected draft would still look pending.
    project = assessed[run_id]["project"]
    return f"{project['project_name']} ({project['project_id']})"


# No project is selected at first, because selecting one starts the review time.
run_id = st.selectbox(
    "Project", sorted(assessed), index=None, format_func=option_text,
    placeholder="Choose a project to start the review", key="review_project")
if run_id is None:
    st.stop()

item = assessed[run_id]
project, draft, state = item["project"], item["draft"], item["state"]
run = workflow.get(run_id)
if run and run.is_open:
    run = workflow.open_review(run_id)
    draft = run.values["status"]

# --- Draft status ---

with st.container(border=True):
    show_chip(draft["evidence_status"], state == "rejected")
    label = NEEDS_APPROVAL if state == "pending" else REVIEW_LABELS[state]
    st.markdown(f"**{label}**")
    if item["model"] == NO_MODEL["offline"]:
        st.warning("This draft was made in offline test mode, without an AI model.",
                   icon=":material/warning:")
    facts = {"Reported status": status_label(project["reported_status"]),
             "Buffer": buffer_text(draft["buffer_days"]),
             "Expected date": draft["expected_date"] or "Unknown",
             "Planned date": project["planned_commissioning_date"],
             "Deadline (synthetic)": project["deadline"]}
    for column, (name, value) in zip(st.columns(len(facts)), facts.items()):
        column.caption(name)
        column.text(value)

st.subheader("Rationale")
if draft["evidence_status"] == "NO_EVIDENCE":
    show_text(missing_evidence(draft["rationale"], item["model"]))
else:
    show_text(original_text(project["project_id"], draft["rationale"]))

# --- Evidence ---

# The draft was made from redacted text. The reviewer sees the original names.
documents = get_cases()[project["project_id"]]["documents"]
source = next((d for d in documents if d["source_id"] == draft["source_id"]), None)
quote = original_text(project["project_id"], draft["quote"])

if quote:
    st.subheader("Quote")
    st.caption("Original quote")
    show_text(quote, source.get("language", "en") if source else "en")
    show_translation(original_text(project["project_id"], draft["quote_en"]))


def show_document(document, quote=None):
    html, found = document_html(document["text"], quote)
    with st.container(border=True):
        show_text(f"{document['source_id']} | {document['date']} | {document['type']}")
        st.html(html)
    return found


st.subheader("Source")
st.caption("Documents are shown with the original names from the source file. "
           + (what_the_llm_saw(run.values["pii_summary"], run.values["run"]["backend"])
              if run else "What the LLM saw is no longer available for this run."))
if source is None:
    st.info("No source was accepted for this draft. Check the grid operator e-mails below.")
elif not show_document(source, quote):
    st.warning("The quote could not be found in this document, so it is not highlighted. "
               "The document may have changed.", icon=":material/warning:")

others = sorted((d for d in documents if d is not source and d["type"] in TRUSTED_SOURCE_TYPES),
                key=lambda d: d["date"], reverse=True)
with st.expander(f"Other grid operator e-mails, newest first ({len(others)})",
                 expanded=source is None):
    st.caption("Check if a newer e-mail changes the date.")
    for document in others:
        show_document(document)

# --- Decision ---

st.subheader("Decision")
record = workflow.store.get(run_id)
if record:
    show_text(f"{REVIEW_LABELS[state]} on {record['decided_at']} by {record['reviewer']}")
    if record["comment"]:
        show_text(f"Comment: {record['comment']}")
elif not (run and run.is_open):
    st.warning("The decision has not been saved yet. Open the Portfolio page and select "
               "Assess portfolio to try again.", icon=":material/warning:")
else:
    # The keys include run_at, so a comment is never carried over to a newer draft.
    run_at = run.values["run"]["run_at"]
    keys = {name: f"{name}_{run_id}_{run_at}"
            for name in ("comment", "reviewer", "approve", "reject")}
    with st.form(f"review_{run_id}_{run_at}", enter_to_submit=False):
        needed = "to reject or approve" if draft["evidence_status"] == "RED" else "to reject"
        st.text_area(f"Comment (required {needed} this status)", key=keys["comment"])
        st.text_input("Your name (required)", key=keys["reviewer"],
                      value=st.session_state.get("reviewer_name", ""),
                      help="The name is saved with the decision. There is no sign-in yet.")
        with st.container(horizontal=True):
            for decision, icon in (("approve", "check"), ("reject", "close")):
                st.form_submit_button(
                    decision.capitalize(), key=keys[decision], icon=f":material/{icon}:",
                    type="primary" if decision == "approve" else "secondary",
                    on_click=submit, args=(decision, run_id, run_at, keys["comment"],
                                           keys["reviewer"]))
