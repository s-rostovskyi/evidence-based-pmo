"""CEO report: approved current statuses only."""
from datetime import datetime, timezone
from html import escape

import streamlit as st

from mvp.ui import get_states, show_text, show_translation
from mvp.views import buffer_text, ceo_report, chip_html, footnote, report_markdown

report = ceo_report(get_states())

st.write("The content was drafted automatically, and a person approved each status.")
if report["offline"]:
    st.warning("Some statuses were made in offline test mode, without an AI model. Do not use "
               "this report for decisions.", icon=":material/warning:")

for column, section in zip(st.columns(len(report["sections"])), report["sections"]):
    column.metric(section["title"], len(section["lines"]), border=True)

created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
st.download_button("Download report (Markdown)", report_markdown(report, created_at),
                   file_name="ceo_report_synthetic.md", mime="text/markdown",
                   icon=":material/download:", on_click="ignore", key="download_report")

for section in report["sections"]:
    st.header(section["title"])
    if not section["lines"]:
        st.write("No projects.")
    for line in section["lines"]:
        with st.container(border=True):
            # One HTML block keeps the chip next to the project name.
            title = f"{line['project']} | Buffer: {buffer_text(line['buffer_days'])}"
            st.html(f"<p style=\"margin:0\">{chip_html(line['status'])}&nbsp; "
                    f"{escape(title)}</p>")
            show_text(line["rationale"])
            show_text(f"Source: {line['source_id']}")
            show_translation(line["quote_en"])

st.caption(footnote(report))
