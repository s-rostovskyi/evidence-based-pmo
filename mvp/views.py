"""What the screens show: project states, the CEO report, colours and document text.

This module does not use Streamlit, so it can be tested on its own. Documents, quotes and
rationales are untrusted text and are always escaped. The system assesses projects, not
people, so nothing here groups or counts by reviewer.
"""
import re
import sqlite3
from html import escape

from mvp.graph import NO_MODEL, ReviewError, WorkflowError
from mvp.letters import LetterError, is_upload

# The same colours as in dashboard/build_dashboard.py. Grey is only for NO_EVIDENCE, and
# blue is only for rejected drafts.
COLOURS = {"RED": "#C0392B", "AMBER": "#E3A008", "GREEN": "#3C8D5A", "NO_EVIDENCE": "#8A949B"}
REJECTED = "#2B95FF"

NEEDS_APPROVAL = "AI-drafted, needs approval"
TRANSLATION_NOTE = ("Machine translation, not checked. The status is based on the original "
                    "quote.")
NO_TRANSLATION = "No English translation available"
REVIEW_LABELS = {"not_assessed": "Not assessed", "pending": f"Pending: {NEEDS_APPROVAL}",
                 "approved": "Approved", "rejected": "Rejected"}
SECTIONS = (("At risk", ("RED", "AMBER")),
            ("No evidence: we don't know yet", ("NO_EVIDENCE",)),
            ("On track", ("GREEN",)))


# --- Colours ---

def status_label(status, rejected=False):
    """The text on a chip. Every chip has text, because colour alone is not enough."""
    return status.replace("_", " ") + (" (rejected)" if rejected else "")


def contrast(colour, other):
    """The WCAG contrast ratio between two colours."""
    def luminance(value):
        parts = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        parts = [p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    light, dark = sorted((luminance(colour), luminance(other)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


# Our own HTML cannot read the active theme reliably, so it never sets a text colour of its
# own: text inherits the theme, and tints and lines are mixed from the status colour or the
# text colour with transparency. TINT and MUTED are the shares used below; the contrast
# test in mvp/tests/test_views.py checks them against both theme backgrounds.
TINT, LINE, MUTED = 16, 18, 70
MONO = "font-family:'IBM Plex Mono',ui-monospace,monospace;font-variant-numeric:tabular-nums"


def chip_html(status, rejected=False):
    """A tinted chip with a status dot. The text label carries the meaning; the dot and the
    tint repeat it in colour."""
    colour = REJECTED if rejected else COLOURS[status]
    return (f'<span style="display:inline-flex;align-items:center;gap:7px;'
            f'background:color-mix(in srgb,{colour} {TINT}%,transparent);color:inherit;'
            f'padding:2px 9px 2px 8px;border-radius:6px;font-weight:500;font-size:0.875rem;'
            f'line-height:20px;white-space:nowrap">'
            f'<span aria-hidden="true" style="width:8px;height:8px;border-radius:50%;'
            f'background:{colour};flex:none"></span>'
            f"{escape(status_label(status, rejected))}</span>")


def differs_html():
    """A quiet note after the evidence chip when it differs from the reported status."""
    return (f' <span style="margin-left:8px;font-size:0.8125rem;font-style:italic;'
            f'color:color-mix(in srgb,currentColor {MUTED}%,transparent)">differs</span>')


# --- Documents ---

def document_html(text, quote=None):
    """Return (safe HTML, whether the quote was found). The text is shown as it is, and the
    quote is highlighted. Differences in spaces and line breaks are ignored."""
    match = None
    if quote and quote.split():
        pattern = r"\s+".join(re.escape(word) for word in quote.split())
        match = re.search(rf"(?<!\w){pattern}(?!\w)", text)
    if match:
        body = (escape(text[:match.start()])
                + '<mark style="background:#FFF1A8;color:#000000">'
                + escape(match.group()) + "</mark>" + escape(text[match.end():]))
    else:
        body = escape(text)
    return f'<div style="white-space:pre-wrap">{body}</div>', match is not None


def what_the_llm_saw(pii_summary, backend):
    """Explain which personal data the LLM could see."""
    if backend == "offline":
        return "No LLM was used for this draft (offline test mode)."
    if backend == "unavailable":
        return "The LLM did not return an answer for this draft."
    if not pii_summary.get("applied"):
        return ("The LLM saw 0 placeholders. Personal data redaction is not active yet, so it "
                "saw the invented names and contact details in these synthetic documents.")
    counts = pii_summary.get("counts") or {}
    found = ", ".join(f"{count} {name}" for name, count in sorted(counts.items()))
    return f"The LLM saw placeholders instead of personal data: {found or '0 found'}."


# --- Projects ---

def project_states(cases, runs, decisions):
    """Return the state of the latest run for each project.

    Only the latest run counts. If a new draft is pending or rejected, an older approved
    status is no longer current and must not be shown in the CEO report.

    Runs with an uploaded letter do not count. The letter is not stored, so the status
    could not be reproduced, and the next daily run would not see the letter.
    """
    runs = [run for run in runs if not is_upload(run.run_id)]
    decisions = [row for row in decisions if not is_upload(row["run_id"])]
    latest = {}

    def add(project_id, run_id, **values):
        # Run IDs end with an ISO date. A saved decision replaces a run with the same ID.
        key = run_id.rsplit(":", 1)[-1]
        if project_id not in latest or key >= latest[project_id]["key"]:
            latest[project_id] = {"key": key, "run_id": run_id, **values}

    for run in runs:
        # A decision that could not be saved yet counts as pending.
        if run.next_step is not None:
            add(run.values["project"]["project_id"], run.run_id, state="pending",
                draft=run.values["status"], model=run.values["run"]["model"])
    for row in decisions:
        add(row["project_id"], row["run_id"], draft=row, model=row["model"],
            state="approved" if row["decision"] == "approve" else "rejected")
    return [{"project": case["project"], "state": "not_assessed", "run_id": None,
             "draft": None, "model": None, **latest.get(project_id, {})}
            for project_id, case in cases.items()]


def upload_states(cases, runs, decisions):
    """The drafts made with an uploaded letter, newest first, in the same form as
    project_states. Projects that are not in cases (for example another split) are left
    out."""
    items = {}
    for run in runs:
        project_id = run.values["project"]["project_id"]
        if is_upload(run.run_id) and run.next_step is not None and project_id in cases:
            items[run.run_id] = {"project": cases[project_id]["project"], "state": "pending",
                                 "run_id": run.run_id, "draft": run.values["status"],
                                 "model": run.values["run"]["model"]}
    for row in decisions:
        if is_upload(row["run_id"]) and row["project_id"] in cases:
            items[row["run_id"]] = {
                "project": cases[row["project_id"]]["project"], "run_id": row["run_id"],
                "draft": row, "model": row["model"],
                "state": "approved" if row["decision"] == "approve" else "rejected"}
    return [items[key] for key in sorted(items, key=lambda k: k.rsplit(":", 1)[-1],
                                         reverse=True)]


def portfolio_rows(states):
    rows = []
    for item in states:
        project, draft = item["project"], item["draft"]
        evidence = ""
        if draft:
            evidence = chip_html(draft["evidence_status"], item["state"] == "rejected")
            if draft["evidence_status"] != project["reported_status"]:
                evidence += differs_html()
        rows.append({
            "Project": project["project_name"], "ID": project["project_id"],
            "Reported status": chip_html(project["reported_status"]),
            "Evidence status": evidence,
            "Buffer (days)": ("" if draft is None else "Unknown"
                              if draft["buffer_days"] is None else str(draft["buffer_days"])),
            "Review": REVIEW_LABELS[item["state"]]})
    return rows


def portfolio_html(rows):
    """The portfolio as an HTML table. Only the chips are HTML; all other values are escaped.
    Lines are mixed from the text colour, so the table works in light and dark mode. IDs and
    buffer days use the code font with tabular figures; numbers are right-aligned."""
    line = f"1px solid color-mix(in srgb,currentColor {LINE}%,transparent)"
    chips = ("Reported status", "Evidence status")
    mono, numeric = ("ID", "Buffer (days)"), ("Buffer (days)",)

    def style(name, head=False):
        parts = [f"padding:7px 10px;border-bottom:{line}",
                 "text-align:right" if name in numeric else "text-align:left"]
        if head:
            parts.append(f"font-weight:500;color:color-mix(in srgb,currentColor {MUTED}%,"
                         f"transparent);font-size:0.8125rem")
        elif name in mono or name in chips:
            # Codes, numbers and chips stay on one line; names and review text may wrap.
            parts.append("white-space:nowrap")
            if name in mono:
                parts.append(MONO)
        return f'style="{";".join(parts)}"'

    head = "".join(f'<th scope="col" {style(name, True)}>{escape(name)}</th>'
                   for name in rows[0])
    body = "".join("<tr>" + "".join(
        f"<td {style(name)}>{value if name in chips else escape(value)}</td>"
        for name, value in row.items()) + "</tr>" for row in rows)
    return (f'<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;'
            f'font-size:0.875rem"><caption style="text-align:left;font-weight:600;'
            f'padding:0 0 10px">Reported and evidence status of all projects</caption>'
            f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")


def portfolio_metrics(states):
    """The counts for the tiles above the portfolio. They count projects, never people.
    Only projects with a current draft count; rejected drafts are left out."""
    current = [item for item in states if item["draft"] and item["state"] != "rejected"]

    def count(test):
        return sum(1 for item in current if test(item["draft"]["evidence_status"], item))
    return {
        "assessed": len(current), "total": len(states),
        "reported_green_evidence_red": count(
            lambda status, item: status == "RED"
            and item["project"]["reported_status"] == "GREEN"),
        "at_risk": count(lambda status, item: status in ("RED", "AMBER")),
        "no_evidence": count(lambda status, item: status == "NO_EVIDENCE"),
        "on_track": count(lambda status, item: status == "GREEN"),
    }


# --- CEO report ---

def one_sentence(text):
    """The first sentence. "4. Oktober" does not end a sentence."""
    text = " ".join((text or "").split())
    return re.split(r"(?<=[.!?])(?<!\b\d\.)(?<!\b\d\d\.)\s+", text)[0]


def missing_evidence(rationale, model):
    """Say what is missing. If the LLM was unavailable, the documents were not checked, so
    the report must not say that the grid operator gave no date."""
    if model == NO_MODEL["unavailable"]:
        return "The documents were not checked because the AI service was unavailable."
    if rationale == "No commissioning date in the evidence":
        return "The grid operator has not given a date, or no date was found."
    return "The evidence needs to be checked: " + one_sentence(rationale)


def ceo_report(states):
    """Return the report sections and the number of projects that are not shown."""
    approved = [item for item in states if item["state"] == "approved"]
    sections = []
    for title, statuses in SECTIONS:
        lines = []
        for status in statuses:
            items = [item for item in approved if item["draft"]["evidence_status"] == status]
            items.sort(key=lambda item: (item["draft"]["buffer_days"] or 0,
                                         item["project"]["project_id"]))
            for item in items:
                draft = item["draft"]
                rationale = (missing_evidence(draft["rationale"], item["model"])
                             if status == "NO_EVIDENCE" else one_sentence(draft["rationale"]))
                lines.append({
                    "project": (f"{item['project']['project_name']} "
                                f"({item['project']['project_id']})"),
                    "status": status, "buffer_days": draft["buffer_days"],
                    "rationale": rationale, "source_id": draft["source_id"] or "None",
                    "quote_en": draft["quote_en"] or NO_TRANSLATION,
                    "run_id": item["run_id"], "model": item["model"]})
        sections.append({"title": title, "lines": lines})
    return {"sections": sections, "not_shown": len(states) - len(approved),
            "total": len(states),
            "offline": any(item["model"] == NO_MODEL["offline"] for item in approved)}


def buffer_text(days):
    if days is None:
        return "unknown"
    return f"{days} day" if abs(days) == 1 else f"{days} days"


def footnote(report):
    return (f"{report['not_shown']} of {report['total']} projects have no approved current "
            "status and are not shown.")


def markdown_text(text):
    """Escape text for Markdown, so a quote cannot add links, images or HTML."""
    return re.sub(r"([\\`*_\[\]<>|~$!#&])", r"\\\1", " ".join(str(text).split()))


def report_markdown(report, created_at):
    """The CEO report as Markdown. ai_generated marks the draft content, as in the decision
    log, because the rationales and translations can be AI output."""
    lines = ["---", "ai_generated: true", "approved_by_person: true",
             "data_label: synthetic", f"created_at: {created_at}", "---", "",
             "# Portfolio status report", "",
             "SYNTHETIC data. The content was drafted automatically, and a person approved "
             f"each status. Translations: {TRANSLATION_NOTE}", ""]
    if report["offline"]:
        lines += ["**OFFLINE TEST MODE:** some statuses were made without an AI model. Do not "
                  "use this report for decisions.", ""]
    lines += [f"- {s['title']}: {len(s['lines'])}" for s in report["sections"]]
    for section in report["sections"]:
        lines += ["", f"## {section['title']}", ""]
        if not section["lines"]:
            lines.append("No projects.")
        for line in section["lines"]:
            lines += [
                f"- **{markdown_text(line['project'])}: {status_label(line['status'])}**, "
                f"buffer: {buffer_text(line['buffer_days'])}",
                f"  - Rationale: {markdown_text(line['rationale'])}",
                f"  - Source: {markdown_text(line['source_id'])}",
                f"  - Quote (English translation): {markdown_text(line['quote_en'])}",
                f"  - Run: {markdown_text(line['run_id'])}; model: "
                f"{markdown_text(line['model'])}"]
    return "\n".join([*lines, "", f"_{footnote(report)}_", ""])


# --- Errors ---

def friendly_error(error):
    """Explain an error in plain English. Details can contain private text, so only messages
    that are written for users are shown."""
    if isinstance(error, (ReviewError, WorkflowError, LetterError)):
        return f"{error}."
    if isinstance(error, sqlite3.Error):
        return "The database could not be used. Close other programs that use it and try again."
    if isinstance(error, OSError):
        return "A file could not be read or saved. Check that it exists and is not open elsewhere."
    return "Something went wrong. Try again, or ask the person who runs the app to check the log."


def assess(workflow, project_ids, on_progress=lambda done, total, project_id: None):
    """Create a draft for each project. If one fails, the others continue. Returns a list of
    (project ID, problem)."""
    problems = []
    for done, project_id in enumerate(project_ids):
        on_progress(done, len(project_ids), project_id)
        try:
            run = workflow.start(project_id)
            if run.is_open and run.values["run"]["backend"] == "unavailable":
                problems.append((project_id, "The AI service was unavailable, so there is no "
                                             "status. Assess the portfolio again to retry."))
        except Exception as error:
            problems.append((project_id, friendly_error(error)))
    on_progress(len(project_ids), len(project_ids), None)
    return problems
