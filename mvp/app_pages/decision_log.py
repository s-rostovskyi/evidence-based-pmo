"""Decision log with filters and a CSV download.

There is deliberately no filter by reviewer, because the system assesses projects, not
people. The reviewer is shown only so that each decision can be traced. The page shows the
columns a reader needs; the CSV download keeps every field, including the run ID.
"""
import streamlit as st

from mvp.store import to_csv
from mvp.ui import get_cases, get_workflow
from mvp.views import COLOURS, DECISION_LABELS, decision_log_html, decision_rows, status_label

records = get_workflow().store.all()
if not records:
    st.info("No decisions have been recorded yet.")
    st.stop()

with st.container(horizontal=True, vertical_alignment="bottom"):
    projects = st.multiselect("Project", sorted({r["project_id"] for r in records}),
                              key="log_projects", placeholder="All projects")
    statuses = st.pills("Evidence status", list(COLOURS), format_func=status_label,
                        selection_mode="multi", key="log_statuses")
    decisions = st.pills("Decision", list(DECISION_LABELS), format_func=DECISION_LABELS.get,
                         selection_mode="multi", key="log_decisions")

shown = [r for r in records
         if (not projects or r["project_id"] in projects)
         and (not statuses or r["evidence_status"] in statuses)
         and (not decisions or r["decision"] in decisions)]

st.caption(f"{len(shown)} of {len(records)} decisions. The CSV has all fields; ai_generated "
           "marks the draft fields. A person provides the decision, comment and reviewer. "
           "Before sharing the file, remove the reviewer and comment columns and check the "
           "rest for personal data.")
st.download_button("Download CSV", to_csv(shown).encode("utf-8-sig"),
                   file_name="decisions_synthetic.csv", mime="text/csv",
                   icon=":material/download:", on_click="ignore", key="download_log")

if shown:
    names = {project_id: case["project"]["project_name"]
             for project_id, case in get_cases().items()}
    st.html(decision_log_html(decision_rows(shown, names)))
else:
    st.info("No decisions match these filters.")
