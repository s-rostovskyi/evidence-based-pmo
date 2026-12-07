"""Portfolio: reported and evidence statuses for all projects."""
import streamlit as st

from mvp.ui import get_cases, get_states, get_workflow, show_error, show_text
from mvp.views import (assess, evidence_options, gaps_first, kpi_tiles_html, portfolio_html,
                       portfolio_metrics, portfolio_rows, reported_vs_evidence_html)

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
    st.html(kpi_tiles_html(states))
    st.html(reported_vs_evidence_html(states))
else:
    st.caption("Evidence statuses appear here after you select Assess portfolio.")

st.html(portfolio_html(portfolio_rows(gaps_first(states))))

# Every colour leads to its source quote. This stays in the session (st.switch_page), so the
# reviewer name and uploaded letters are kept; a link in the table would reload the page.
options = dict(evidence_options(states))
if options:
    with st.container(horizontal=True, vertical_alignment="bottom"):
        chosen = st.selectbox("Project", list(options), format_func=options.get,
                              key="open_project", width=360)
        if st.button("Open evidence", key="open_evidence", icon=":material/plagiarism:"):
            st.session_state.review_select = chosen
            st.switch_page("app_pages/review.py")
