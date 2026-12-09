"""Portfolio: reported and evidence statuses for all projects."""
import streamlit as st

from mvp.ui import get_cases, get_states, get_upload_states, get_workflow, show_error, show_text
from mvp.views import (LETTER_COLUMN, assess, evidence_options, gaps_first, kpi_tiles_html,
                       latest_letter_checks, letter_check_html, letter_checks_caption,
                       markdown_text, portfolio_html, portfolio_metrics, portfolio_rows,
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
    # The selector under the table starts on the first gap again, even if a letter check
    # was chosen before.
    st.session_state.pop("open_project", None)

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

letters = get_upload_states()
rows = portfolio_rows(gaps_first(states))
if letters:
    # The latest letter check per project, next to the regular assessment. The row edge
    # and the order of the rows describe the regular assessment only.
    latest = latest_letter_checks(letters)
    for row in rows:
        row[LETTER_COLUMN] = letter_check_html(latest.get(row["ID"]))
# Every colour leads to its source quote. This stays in the session (st.switch_page), so the
# reviewer name and uploaded letters are kept; a link in the table would reload the page.
# Above the table, so the reviewer does not scroll past 30 rows to open a draft.
options = dict(evidence_options(states, letters))
if options:
    with st.container(horizontal=True, vertical_alignment="bottom"):
        chosen = st.selectbox("Project", list(options), format_func=options.get,
                              key="open_project", width=360)
        if st.button("Open evidence", key="open_evidence", icon=":material/plagiarism:"):
            st.session_state.review_select = chosen
            st.switch_page("app_pages/review.py")

if letters:
    st.caption(markdown_text(letter_checks_caption(states, latest)))  # names are data
st.html(portfolio_html(rows))
