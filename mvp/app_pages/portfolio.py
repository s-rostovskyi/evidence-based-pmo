"""Portfolio: reported and evidence statuses for all projects."""
import streamlit as st

from mvp.ui import get_cases, get_states, get_workflow, show_error, show_text
from mvp.views import (assess, portfolio_html, portfolio_metrics, portfolio_rows,
                       reported_vs_evidence_html)

workflow = get_workflow()
cases = get_cases()

st.write("Evidence statuses are AI-drafted and need a project manager's approval. "
         "A rejected draft has a dashed outline and is marked (rejected).")

if st.button("Assess portfolio", key="assess", type="primary",
             icon=":material/play_arrow:"):
    progress = st.progress(0.0, text="Starting the assessment...")

    def update(done, total, project_id):
        text = f"Assessing {project_id} ({done + 1} of {total})" if project_id else "Assessment finished"
        progress.progress(done / total if total else 1.0, text=text)

    try:
        workflow.finish_recording()
    except Exception as error:
        show_error(error)
    problems = assess(workflow, list(cases), update)
    st.session_state.assessment = {"total": len(cases), "problems": problems}

if workflow.config.llm_backend == "live":
    st.caption("Assessing uses the paid AI service: one draft per project per day (UTC). "
               "Projects without an AI answer can be assessed again.")

result = st.session_state.get("assessment")
if result:
    problems = result["problems"]
    completed = result["total"] - len(problems)
    message = f"{completed} of {result['total']} projects assessed."
    if problems:
        st.warning(f"{message} {len(problems)} could not be assessed:", icon=":material/warning:")
        for project_id, problem in problems:
            show_text(f"{project_id}: {problem}")
    else:
        st.success(message, icon=":material/check_circle:")

states = get_states()
metrics = portfolio_metrics(states)
if metrics["assessed"]:
    tiles = [
        ("Reported GREEN, evidence RED", metrics["reported_green_evidence_red"],
         "Projects reported as GREEN whose current evidence status is RED; rejected drafts "
         "are not counted."),
        ("At risk (RED or AMBER)", metrics["at_risk"],
         "Projects whose current evidence status is RED or AMBER; rejected drafts are not "
         "counted."),
        ("No evidence", metrics["no_evidence"],
         "No checked commissioning date in the evidence. Read the grid operator e-mails. "
         "Rejected drafts are not counted."),
        ("On track", metrics["on_track"],
         "Projects whose current evidence status is GREEN; rejected drafts are not counted."),
    ]
    # st.metric shortens labels that do not fit on one line, so each tile is as wide as its
    # label needs. Measured: no label is cut at 1280 px.
    for column, (label, value, help_text) in zip(st.columns([2.2, 1.8, 1.2, 1]), tiles):
        column.metric(label, value, help=help_text, border=True)
    st.html(reported_vs_evidence_html(states))

st.html(portfolio_html(portfolio_rows(states)))
