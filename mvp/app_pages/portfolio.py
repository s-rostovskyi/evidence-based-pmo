"""Portfolio: reported and evidence statuses for all projects."""
import streamlit as st

from mvp.ui import get_cases, get_states, get_workflow, show_error, show_text
from mvp.views import NEEDS_APPROVAL, assess, portfolio_html, portfolio_rows

workflow = get_workflow()
cases = get_cases()

st.write(f"Until a person decides, every evidence status is marked **{NEEDS_APPROVAL}**. "
         "A rejected draft is shown in blue.")

if st.button("Assess portfolio", key="assess", type="primary",
             icon=":material/play_arrow:"):
    progress = st.progress(0.0, text="Starting...")

    def update(done, total, project_id):
        text = f"Assessing {project_id} ({done + 1} of {total})" if project_id else "Finished"
        progress.progress(done / total if total else 1.0, text=text)

    try:
        workflow.finish_recording()
    except Exception as error:
        show_error(error)
    problems = assess(workflow, list(cases), update)
    st.session_state.assessment = {"total": len(cases), "problems": problems}

if workflow.config.llm_backend == "live":
    st.caption("This can make paid API calls. Each project gets one draft per day (UTC). "
               "Drafts without an AI answer can be tried again.")

result = st.session_state.get("assessment")
if result:
    problems = result["problems"]
    completed = result["total"] - len(problems)
    message = f"{completed} of {result['total']} projects completed."
    if problems:
        st.warning(f"{message} {len(problems)} had a problem:", icon=":material/warning:")
        for project_id, problem in problems:
            show_text(f"{project_id}: {problem}")
    else:
        st.success(message, icon=":material/check_circle:")

st.html(portfolio_html(portfolio_rows(get_states())))
