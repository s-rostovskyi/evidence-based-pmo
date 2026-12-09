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
    st.info("No decisions yet. Approve or reject a draft on the Project review page, and it "
            "appears here.", icon=":material/history:")
    st.stop()

# Multiselects, not pills: a selected pill draws its label in the accent colour, 3.2:1 on
# the dark page (WCAG 1.4.3 needs 4.5:1), and shows the selection by colour alone.
with st.container(horizontal=True, vertical_alignment="bottom"):
    projects = st.multiselect("Project", sorted({r["project_id"] for r in records}),
                              key="log_projects", placeholder="All projects")
    statuses = st.multiselect("Evidence status", list(COLOURS), format_func=status_label,
                              key="log_statuses", placeholder="All statuses")
    decisions = st.multiselect("Decision", list(DECISION_LABELS),
                               format_func=DECISION_LABELS.get, key="log_decisions",
                               placeholder="All decisions")

shown = [r for r in records
         if (not projects or r["project_id"] in projects)
         and (not statuses or r["evidence_status"] in statuses)
         and (not decisions or r["decision"] in decisions)]

st.caption(f"Showing {len(shown)} of {len(records)} decisions.")
st.download_button("Download decisions (CSV)", to_csv(shown).encode("utf-8-sig"),
                   file_name="decisions_synthetic.csv", mime="text/csv",
                   icon=":material/download:", on_click="ignore", key="download_log",
                   disabled=not shown,
                   help="The CSV has every field. Its ai_generated column marks the drafted "
                        "fields; the decision, comment and reviewer come from a person. Before "
                        "sharing it, remove the reviewer and comment columns and check the "
                        "rest for personal data.")

if shown:
    names = {project_id: case["project"]["project_name"]
             for project_id, case in get_cases().items()}
    st.html(decision_log_html(decision_rows(shown, names)))
else:
    st.info("No decisions match these filters. Clear a filter to see more.",
            icon=":material/filter_alt_off:")
