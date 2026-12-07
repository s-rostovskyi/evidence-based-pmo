"""CEO report: approved current statuses only."""
from datetime import datetime, timezone
import streamlit as st

from mvp.ui import get_states, get_workflow, show_text, show_translation
from mvp.views import (CEO_INTRO, ceo_report, coverage_html, footnote, next_step, report_line_html,
                       report_markdown, section_html, source_html)

report = ceo_report(get_states())

st.write(CEO_INTRO)
# In offline mode the banner above already says it; in live mode a status approved earlier
# in offline mode still needs this warning.
if report["offline"] and get_workflow().config.llm_backend != "offline":
    st.warning("Some statuses were made in offline test mode, without an AI model. Do not use "
               "this report for decisions.", icon=":material/warning:")

# Coverage comes first: with few approvals the tiles alone would read as a calm portfolio.
st.html(coverage_html(report))
st.caption("Counts below include approved statuses only.")

HELP = {"No evidence": "We don't know yet: there is no checked commissioning date."}
for column, section in zip(st.columns(len(report["sections"])), report["sections"]):
    column.metric(section["title"], len(section["lines"]), border=True,
                  help=HELP.get(section["title"]))

created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
st.download_button("Download report (Markdown)", report_markdown(report, created_at),
                   file_name="ceo_report_synthetic.md", mime="text/markdown",
                   icon=":material/download:", on_click="ignore", key="download_report")

# Every section has the same head, empty or not, so the report reads as one list.
for section in report["sections"]:
    st.html(section_html(section))
    for line in section["lines"]:
        with st.container(border=True):
            st.html(report_line_html(line))
            show_text(line["rationale"])
            st.html(source_html(line["source_id"]))
            show_translation(line["quote_en"])

# The next step is only for the page; the downloaded report keeps the plain footnote.
st.caption(" ".join(filter(None, (footnote(report), next_step(report)))))
