"""What the screens show: project states, the CEO report, colours and document text.

This module does not use Streamlit, so it can be tested on its own. Documents, quotes and
rationales are untrusted text and are always escaped. The system assesses projects, not
people, so nothing here groups or counts by reviewer.
"""
import re
import sqlite3
from datetime import datetime
from html import escape

from mvp.graph import NO_MODEL, ReviewError, WorkflowError
from mvp.letters import LetterError, is_upload

# Status colours tuned for the dark page. They are the app's own set: the Tableau dashboard
# is drawn on white and keeps its own colours in dashboard/build_dashboard.py. Grey is only
# for NO_EVIDENCE. A rejected draft has no colour of its own (see chip_html).
COLOURS = {"RED": "#E5534B", "AMBER": "#D99A1E", "GREEN": "#4CC27F", "NO_EVIDENCE": "#7A818C"}

NEEDS_APPROVAL = "AI-drafted, needs approval"
TRANSLATION_NOTE = ("Machine translation, not checked. The status is based on the original "
                    "quote.")
NO_TRANSLATION = "No English translation available"
REVIEW_LABELS = {"not_assessed": "Not assessed", "pending": NEEDS_APPROVAL,
                 "approved": "Approved", "rejected": "Rejected"}
SECTIONS = (("At risk", ("RED", "AMBER")),
            ("No evidence", ("NO_EVIDENCE",)),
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


# The app has one theme ("Slate", mvp/.streamlit/config.toml), so our own HTML uses its
# tokens directly. The contrast tests in mvp/tests/test_views.py check every pair.
PAGE, PANEL = "#1C1E22", "#23262B"
HAIRLINE, CONTROL_BORDER = "#353A41", "#6E7581"
TEXT, SECONDARY_TEXT = "#E8EAED", "#A3A9B2"
FOCUS = "#749DF4"  # link and focus colour (linkColor in config.toml)
TINT = 16  # percent of the status colour in a chip's background, over the panel


def mix(colour, share, background):
    """A colour at share percent over a background, as a solid hex value."""
    def channels(value):
        return [int(value[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(c * share / 100 + b * (1 - share / 100)):02X}"
                         for c, b in zip(channels(colour), channels(background)))


SECONDARY = f"color:{SECONDARY_TEXT}"
LINE = f"1px solid {HAIRLINE}"
MONO = "font-family:'Roboto Mono',ui-monospace,monospace;font-variant-numeric:tabular-nums"


def chip_html(status, rejected=False, large=False, wrap=False):
    """A status chip. The text label carries the meaning; the dot and the tint repeat it in
    colour. A rejected draft is a dashed outline chip with a hollow ring in the status
    colour and a secondary label, so it reads as set aside without a colour of its own.
    The large chip heads the Project review page. A wrap chip may break its label between
    words (for example before "(rejected)"), for a narrow table column."""
    colour = COLOURS[status]
    size, padding, dot = (("1rem;line-height:24px", "4px 12px 4px 10px", 10) if large
                          else ("0.875rem;line-height:20px", "2px 9px 2px 8px", 8))
    if rejected:
        # 1px less padding all round, so the dashed border keeps the chip's size.
        padding = " ".join(f"{int(part[:-2]) - 1}px" for part in padding.split())
        box, label = f"border:1px dashed {CONTROL_BORDER}", SECONDARY_TEXT
        mark = f"border:2px solid {colour};box-sizing:border-box"
    else:
        box, label, mark = f"background:{mix(colour, TINT, PANEL)}", TEXT, f"background:{colour}"
    return (f'<span style="display:inline-flex;align-items:center;gap:7px;{box};'
            f'color:{label};padding:{padding};border-radius:4px;font-weight:500;'
            f'font-size:{size};white-space:{"normal" if wrap else "nowrap"}">'
            f'<span aria-hidden="true" style="width:{dot}px;height:{dot}px;border-radius:50%;'
            f'{mark};flex:none"></span>'
            f"{escape(status_label(status, rejected))}</span>")


def review_title_html(project, label):
    """The head of the Project review page: project name, ID and the approval label. The
    statuses are in the gap block (gap_block_html). All text is escaped."""
    small = f"font-size:0.8125rem;{SECONDARY}"
    return (f'<div style="display:flex;align-items:baseline;gap:8px 12px;flex-wrap:wrap">'
            f'<span style="font-size:1.25rem;font-weight:600">'
            f'{escape(project["project_name"])}</span>'
            f'<span style="{MONO};{small}">{escape(project["project_id"])}</span>'
            f'<span style="font-weight:500">{escape(label)}</span></div>')


def gap_block_html(project, status, rejected, buffer_days):
    """The reported status and the evidence status side by side, with the buffer in days.
    If they differ and the draft is current (not rejected), the block gets a 3px left edge
    in the evidence colour, like the portfolio rows. All text is escaped."""
    edge = (f";box-shadow:inset 3px 0 0 {COLOURS[status]}"
            if not rejected and status != project["reported_status"] else "")
    small = f"font-size:0.8125rem;{SECONDARY}"
    text = buffer_text(buffer_days)
    buffer = (f'<span style="{MONO};font-size:1.25rem;line-height:32px">'
              f'{escape(text[:1].upper() + text[1:])}</span>'  # "Unknown", as in the facts
              f'{late_html(buffer_days)}')

    def cell(name, body):
        return (f'<div><div style="{small};margin-bottom:6px">{escape(name)}</div>'
                f'{body}</div>')
    return (f'<div style="background:{PANEL};border:{LINE};border-radius:6px;'
            f'padding:16px 16px 16px 19px{edge}">'
            f'<div style="display:flex;gap:16px 32px;flex-wrap:wrap;align-items:flex-end">'
            f'{cell("Reported", chip_html(project["reported_status"], large=True))}'
            f'{cell("Evidence", chip_html(status, rejected, large=True))}'
            f'{cell("Buffer", buffer)}'
            f'</div></div>')


def facts_html(facts):
    """Name and value pairs in one row. Values use the code font with tabular figures."""
    cells = "".join(
        f'<div style="min-width:120px"><div style="font-size:0.8125rem;{SECONDARY}">'
        f'{escape(name)}</div><div style="{MONO}">{escape(str(value))}</div></div>'
        for name, value in facts.items())
    return f'<div style="display:flex;gap:16px 32px;flex-wrap:wrap">{cells}</div>'


def provisional_facts(provisional):
    """The copy of the Project review block for a provisional date after the deadline
    (rules.check_evidence, field "provisional"). The draft stays NO_EVIDENCE, so no text
    names a status colour. Plain text; the page escapes it."""
    days = buffer_text(provisional["days_after_deadline"])
    date = provisional["provisional_date"]
    return {
        "title": "Provisional date after the deadline",
        "explanation": "The grid operator has not confirmed this date yet, so it does not "
                       "set a colour.",
        "facts": {"Deadline (synthetic)": provisional["deadline"],
                  "Provisional date (grid operator)": date,
                  "After the deadline": days},
        "consequence": f"If the grid operator confirms this date, commissioning is {days} "
                       "after the deadline.",
        "next_step": "Next step: ask the grid operator to confirm the date before the next "
                     "report.",
        "decision_note": f"Approve confirms that no date is confirmed yet. It does not accept "
                         f"{date} as the new date.",
    }


def differs_html():
    """A note after the evidence chip when it differs from the reported status. It is the
    point of the portfolio view, so it uses the normal text colour."""
    return ' <span style="margin-left:8px;font-size:0.8125rem;font-weight:500">differs</span>'


# --- Documents ---

# Percent of the status colour behind a highlighted quote. At 22 the 2px underline in the
# status colour keeps 3:1 against the highlight itself for every status (NO_EVIDENCE grey was
# 2.8:1 at 30), and the text keeps more than 9:1.
HIGHLIGHT_SHARE = 22


def highlight_colour(status):
    """The background of a highlighted quote: the evidence colour over the page, which is
    the background of the bordered document box."""
    return mix(COLOURS.get(status, COLOURS["NO_EVIDENCE"]), HIGHLIGHT_SHARE, PAGE)


def phrase_span(text, phrase):
    """(start, end) of a phrase in the text, ignoring differences in spaces and line
    breaks, or None."""
    if not phrase or not phrase.split():
        return None
    pattern = r"\s+".join(re.escape(word) for word in phrase.split())
    match = re.search(rf"(?<!\w){pattern}(?!\w)", text)
    return match.span() if match else None


def document_html(text, quote=None, status=None):
    """Return (safe HTML, whether the quote was found). The text is shown as it is, and the
    quote is highlighted in the evidence colour, with a 2px underline so the highlight does
    not rest on the tint alone. Differences in spaces and line breaks are ignored.
    quote may also be a list of phrases: each one is highlighted, overlapping phrases are
    merged, and "found" is True only if every phrase is in the text."""
    phrases = [quote] if quote is None or isinstance(quote, str) else list(quote)
    spans = [phrase_span(text, phrase) for phrase in phrases]
    found = bool(spans) and all(spans)
    merged = []
    for start, end in sorted(span for span in spans if span):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    mark = (f'<mark style="background:{highlight_colour(status)};color:{TEXT};'
            f'text-decoration:underline 2px {COLOURS.get(status, COLOURS["NO_EVIDENCE"])};'
            f'text-underline-offset:3px;border-radius:2px">')
    body, at = "", 0
    for start, end in merged:
        body += escape(text[at:start]) + mark + escape(text[start:end]) + "</mark>"
        at = end
    body += escape(text[at:])
    return f'<div style="white-space:pre-wrap">{body}</div>', found


def document_meta_html(document):
    """The line above a source document: its ID and date in the code font, its type in
    secondary text. All text is escaped."""
    return (f'<div style="display:flex;gap:4px 16px;flex-wrap:wrap;font-size:0.8125rem">'
            f'<span style="{MONO}">{escape(str(document["source_id"]))}</span>'
            f'<span style="{MONO}">{escape(str(document["date"]))}</span>'
            f'<span style="{SECONDARY}">{escape(str(document["type"]))}</span></div>')


def what_the_llm_saw(pii_summary, backend):
    """Explain which personal data the LLM could see."""
    if backend == "offline":
        return "No AI model was used for this draft (offline test mode)."
    if backend == "unavailable":
        return "The AI service did not return an answer for this draft."
    if not pii_summary.get("applied"):
        return ("The AI model saw no placeholders: redaction is off, so it saw the invented "
                "names in these synthetic documents.")
    counts = pii_summary.get("counts") or {}
    found = ", ".join(f"{count} {name}" for name, count in sorted(counts.items()))
    return f"The AI model saw placeholders instead of personal data: {found or '0 found'}."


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


def is_gap(item):
    """A current (not rejected) draft whose evidence status differs from the reported one."""
    return bool(item["draft"]) and item["state"] != "rejected" and (
        item["draft"]["evidence_status"] != item["project"]["reported_status"])


def gaps_first(states):
    """The portfolio order: gaps first, by evidence status in the fixed order of COLOURS,
    then every other project in its original order."""
    order = list(COLOURS)
    gaps = sorted((item for item in states if is_gap(item)),
                  key=lambda item: (order.index(item["draft"]["evidence_status"]),
                                    item["project"]["project_id"]))
    return gaps + [item for item in states if not is_gap(item)]


def muted_html(text):
    return f'<span style="{SECONDARY}">{escape(text)}</span>'


def draft_option_text(item):
    """The label of a draft in the "Open evidence" and Project review selectors: project
    name and ID, and for a letter check the uploaded letter's ID. No status here: the
    browser does not update the text of the selected option, so a rejected draft would
    still look pending."""
    project = item["project"]
    text = f"{project['project_name']} ({project['project_id']})"
    run_id = item["run_id"]
    return f"{text}, uploaded letter {run_id.split(':', 1)[1]}" if is_upload(run_id) else text


def evidence_options(states, letters=()):
    """(run ID, label) of every project with a draft, gaps first, then the letter checks
    newest first, for the "Open evidence" control under the portfolio table. Opening a
    draft stays in the Streamlit session, so the reviewer name and uploaded letters are
    kept (an HTML link would reload the page)."""
    drafts = [item for item in gaps_first(states) if item["draft"]] + list(letters)
    return [(item["run_id"], draft_option_text(item)) for item in drafts]


def latest_letter_checks(letters):
    """{project ID: letter check} with the newest check per project. letters is newest
    first (upload_states), so the first check of a project wins."""
    latest = {}
    for item in letters:
        latest.setdefault(item["project"]["project_id"], item)
    return latest


def letter_check_html(item):
    """The "Letter check" cell of the portfolio table: the letter's status as a chip, and
    under it the approval label in secondary text. A rejected check is the dashed chip
    alone, because the chip already says "(rejected)". The chip may break before
    "(rejected)" when the table is narrow (1366 px). The cell does not compare with the
    reported status: the gap edge and the row order describe the regular assessment only.
    Empty without a check. Everything is escaped."""
    if not item:
        return ""
    rejected = item["state"] == "rejected"
    chip = chip_html(item["draft"]["evidence_status"], rejected, wrap=True)
    if rejected:
        return chip
    return (chip + f'<div style="font-size:0.8125rem;{SECONDARY};margin-top:2px">'
                   f'{escape(REVIEW_LABELS[item["state"]])}</div>')


def letter_checks_differ(states, latest):
    """Project names whose current (not rejected) letter check differs from the current
    evidence status of the regular assessment. Projects without a current regular draft
    are left out, because there is nothing to differ from."""
    names = []
    for item in states:
        letter = latest.get(item["project"]["project_id"])
        if (letter and letter["state"] != "rejected" and item["draft"]
                and item["state"] != "rejected"
                and letter["draft"]["evidence_status"] != item["draft"]["evidence_status"]):
            names.append(item["project"]["project_name"])
    return names


LETTER_CHECKS_NOTE = "Letter checks are separate drafts and do not change the CEO report."


def letter_checks_caption(states, latest):
    """The caption above the portfolio table when there are letter checks."""
    names = letter_checks_differ(states, latest)
    if not names:
        return LETTER_CHECKS_NOTE
    verb = "differs" if len(names) == 1 else "differ"
    noun = "letter check" if len(names) == 1 else "letter checks"
    return (f"{LETTER_CHECKS_NOTE} {len(names)} {noun} {verb} from the current assessment: "
            f"{', '.join(names)}.")


def portfolio_rows(states):
    """One row per project. Evidence and Approval hold HTML; everything in them is escaped.
    Approved, rejected and not assessed rows show their approval in secondary text,
    so the drafts that need a person stand out."""
    rows = []
    for item in states:
        project, draft = item["project"], item["draft"]
        if draft:
            # A rejected chip may break before "(rejected)", so the table still fits the main
            # column at 1366 px next to the Letter check column.
            rejected = item["state"] == "rejected"
            evidence = chip_html(draft["evidence_status"], rejected, wrap=rejected)
            if draft["evidence_status"] != project["reported_status"]:
                evidence += differs_html()
            if rejected:
                # The cell is nowrap; without this the wrapping chip takes the whole cell
                # and pushes "differs" into the Source column.
                evidence = f'<span style="white-space:normal">{evidence}</span>'
            source = draft["source_id"] or "No source"
        else:
            evidence, source = muted_html(REVIEW_LABELS["not_assessed"]), ""
        approval = REVIEW_LABELS[item["state"]]
        rows.append({
            "Project": project["project_name"], "ID": project["project_id"],
            "Reported status": chip_html(project["reported_status"]),
            "Evidence status": evidence, "Source": source,
            "Buffer (days)": ("" if draft is None else "Unknown"
                              if draft["buffer_days"] is None else str(draft["buffer_days"])),
            "Approval": escape(approval) if item["state"] == "pending" else muted_html(approval)})
    return rows


LETTER_COLUMN = "Letter check"


def portfolio_html(rows):
    """The portfolio as an HTML table. IDs and buffer days use the code font with tabular
    figures; numbers are right-aligned. A row whose current draft differs from the
    reported status gets a left edge in the evidence colour; the "differs" note says the
    same in words. A rejected draft is not current, so its row gets no edge."""
    def edge(row):
        return next((colour for status, colour in COLOURS.items()
                     if row["Evidence status"] == chip_html(status) + differs_html()), None)
    return table_html(rows, "Reported and evidence status of all projects",
                      chips=("Reported status", "Evidence status"),
                      markup=("Approval", LETTER_COLUMN),
                      mono=("ID", "Source", "Buffer (days)"), numeric=("Buffer (days)",),
                      edge=[edge(row) for row in rows])


SCROLL_STYLE = (f"<style>.pmo-scroll:focus-visible{{outline:2px solid {FOCUS};"
                "outline-offset:2px}</style>")


def table_html(rows, caption, chips=(), mono=(), numeric=(), edge=(), nowrap=(), markup=()):
    """A table in our own HTML. Only the chip and markup columns hold HTML (built and escaped
    by this module); all other values are escaped. Chips stay on one line; markup may wrap,
    so the table fits the main column at 1280 px. edge holds, by row position, a colour for a 3px
    left edge on the row's first cell, or None. nowrap columns keep their head and values on
    one line."""

    def style(name, head=False):
        parts = [f"padding:7px 10px;border-bottom:{LINE}",
                 "text-align:right" if name in numeric else "text-align:left"]
        if name in nowrap:
            parts.append("white-space:nowrap")
        if head:
            parts.append(f"font-weight:500;{SECONDARY};font-size:0.8125rem")
        elif name in mono or name in chips:
            # Codes, numbers and chips stay on one line; names and free text may wrap.
            parts.append("white-space:nowrap")
            if name in mono:
                parts.append(MONO)
        return f'style="{";".join(parts)}"'

    head = "".join(f'<th scope="col" {style(name, True)}>{escape(name)}</th>'
                   for name in rows[0])
    def cell(index, position, name, value):
        attributes = style(name)
        if position == 0 and index < len(edge) and edge[index]:
            attributes = attributes[:-1] + f';box-shadow:inset 3px 0 0 {edge[index]}"'
        html = name in chips or name in markup
        return f"<td {attributes}>{value if html else escape(value)}</td>"

    body = "".join("<tr>" + "".join(cell(index, position, name, value)
                                    for position, (name, value) in enumerate(row.items()))
                   + "</tr>" for index, row in enumerate(rows))
    # A table that is wider than the column scrolls inside its own box. The box can take the
    # keyboard focus (tabindex, WCAG 2.1.1) and is named by the caption for screen readers.
    return (f'{SCROLL_STYLE}<div class="pmo-scroll" tabindex="0" role="region" '
            f'aria-label="{escape(caption, quote=True)}" style="overflow-x:auto">'
            f'<table style="width:100%;border-collapse:collapse;'
            f'font-size:0.875rem"><caption style="text-align:left;font-weight:600;'
            f'padding:0 0 10px">{escape(caption)}</caption>'
            f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")


DECISION_LABELS = {"approve": "Approved", "reject": "Rejected"}


def minute_text(timestamp):
    """An ISO time as "2026-12-03 18:05" (the stored time zone, UTC)."""
    return datetime.fromisoformat(timestamp).strftime("%Y-%m-%d %H:%M")


LETTER_CHECK_LABEL = "Letter check"


def project_cell_html(name, run_id):
    """The Project cell of the Decision log: the escaped name, and for a decision on an
    uploaded letter a second line in secondary text, so it is not mistaken for the regular
    decision on the same project."""
    if not is_upload(run_id or ""):
        return escape(name)
    return (f'{escape(name)}<div style="font-size:0.8125rem;{SECONDARY}">'
            f"{LETTER_CHECK_LABEL}</div>")


def decision_rows(records, names):
    """The rows the Decision log page shows, newest decision first. The CSV download keeps
    all fields; names maps project IDs to project names. Project holds HTML (escaped)."""
    return [{"Decided (UTC)": minute_text(r["decided_at"]),
             "Project": project_cell_html(names.get(r["project_id"], r["project_id"]),
                                          r.get("run_id")),
             "ID": r["project_id"],
             "Evidence status": chip_html(r["evidence_status"], r["decision"] == "reject"),
             "Decision": DECISION_LABELS[r["decision"]], "Reviewer": r["reviewer"],
             "Comment": r["comment"] or ""}
            for r in sorted(records, key=lambda r: r["decided_at"], reverse=True)]


def decision_log_html(rows):
    return table_html(rows, "Recorded decisions, newest first", chips=("Evidence status",),
                      markup=("Project",), mono=("Decided (UTC)", "ID"),
                      nowrap=("Decided (UTC)", "Project", "Evidence status", "Decision",
                              "Reviewer"))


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


# KPI tiles above the portfolio: our own HTML, so the gap tile can carry the status colour
# (st.metric cannot). A <dl> keeps each label with its number for screen readers.
GAP_TILE_BORDER = mix(COLOURS["RED"], 75, HAIRLINE)  # 3:1 on the page and the panel
TILES_NOTE = "Rejected drafts are not counted."
KPI_STYLE = (
    "<style>.pmo-kpi-wrap{container-type:inline-size}"
    ".pmo-kpi{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}"
    "@container (max-width:1099px){.pmo-kpi{grid-template-columns:repeat(2,minmax(0,1fr))}}"
    "</style>")


def kpi_tiles(states):
    """(label, count, footnote HTML, title) for each tile, in the order shown. Counts come
    from portfolio_metrics: projects, never people."""
    metrics = portfolio_metrics(states)
    small = "font-size:12px"
    gap_note = (f'<span style="display:inline-flex;align-items:center;gap:6px;flex-wrap:wrap">'
                f'{chip_html("GREEN")}<span>to</span>{chip_html("RED")}'
                f'<span>review these first</span></span>')
    return [
        ("Reported GREEN, evidence RED", metrics["reported_green_evidence_red"], gap_note,
         "Projects reported as GREEN whose current evidence status is RED."),
        ("At risk (RED or AMBER)", metrics["at_risk"],
         f'<span style="{small}">Current evidence status RED or AMBER</span>',
         "Projects whose current evidence status is RED or AMBER."),
        ("No evidence", metrics["no_evidence"],
         f'<span style="{small}">No checked date: read the grid operator e-mails</span>',
         "No checked commissioning date in the evidence. Read the grid operator e-mails."),
        ("On track", metrics["on_track"],
         f'<span style="{small}">Current evidence status GREEN</span>',
         "Projects whose current evidence status is GREEN."),
    ]


def kpi_tiles_html(states):
    """The four tiles as HTML: 4 columns, 2 when the main column is narrower than 1100 px.
    Only the first tile, the gap between reported and evidence status, has a status
    colour."""
    tiles = []
    for index, (label, count, note, title) in enumerate(kpi_tiles(states)):
        border = GAP_TILE_BORDER if index == 0 else HAIRLINE
        tiles.append(
            f'<div title="{escape(title, quote=True)}" style="background:{PANEL};'
            f'border:1px solid {border};border-radius:6px;padding:16px;min-width:0">'
            f'<dt style="font-size:13px;{SECONDARY}">{escape(label)}</dt>'
            f'<dd style="margin:4px 0 0;font-size:30px;line-height:38px;font-weight:500;'
            f'color:{TEXT};{MONO}">{count}</dd>'
            f'<dd style="margin:6px 0 0;font-size:12px;line-height:20px;{SECONDARY}">'
            f'{note}</dd></div>')
    return (f'{KPI_STYLE}<div class="pmo-kpi-wrap">'
            f'<dl class="pmo-kpi" style="margin:0;padding:0">{"".join(tiles)}</dl>'
            f'<div style="margin-top:8px;font-size:12px;{SECONDARY}">{TILES_NOTE}</div></div>')


# The Reported vs evidence chart is plain HTML: st.html removes SVG (its sanitiser allows
# HTML only). Bars are flex rows, so text never scales and stays 13px at any width. A count
# is written in a segment only if the segment is at least LABEL_MIN_WIDTH px wide at
# CHART_MIN_WIDTH, the narrowest the chart is drawn (the main column at 1366 px is wider).
CHART_MIN_WIDTH, BAR_HEIGHT, BAR_GAP, LABEL_MIN_WIDTH = 720, 22, 2, 14
SEGMENT_TEXT = "#14161A"  # counts inside segments: at least 4.5:1 on every status colour
# (bar title, key, words for the projects the bar has no status for)
BARS = (("Reported by project managers", "reported", "no reported status"),
        ("Evidence found by the assistant", "evidence", "no current draft"))


def gap_counts(states):
    """Projects per status for the two bars, in the fixed order of COLOURS. Reported counts
    every shown project; evidence counts current drafts only (a rejected draft is not
    current), so it can add up to less than the total. Counts projects, never people."""
    reported = {status: 0 for status in COLOURS}
    evidence = {status: 0 for status in COLOURS}
    for item in states:
        if item["project"]["reported_status"] in reported:
            reported[item["project"]["reported_status"]] += 1
        if item["draft"] and item["state"] != "rejected":
            evidence[item["draft"]["evidence_status"]] += 1
    return {"reported": reported, "evidence": evidence, "total": len(states)}


def segment_width(count, parts, total):
    """A segment's width in px when the chart is CHART_MIN_WIDTH wide, with a gap between
    the parts of the bar."""
    return (CHART_MIN_WIDTH - BAR_GAP * (parts - 1)) * count / total


def reported_vs_evidence_html(states):
    """Two 100% bars: the status the project managers reported and the status the evidence
    supports, for the same projects. Colours follow the status, never the rank; the legend,
    the counts, the tooltips and the aria-label carry the same numbers in words. All text
    is escaped."""
    data = gap_counts(states)
    total = data["total"]
    legend = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:6px">'
        f'<span aria-hidden="true" style="width:10px;height:10px;border-radius:2px;'
        f'background:{colour}"></span>{escape(status_label(status))}</span>'
        for status, colour in COLOURS.items())
    if total - sum(data["evidence"].values()):
        legend += ('<span style="display:inline-flex;align-items:center;gap:6px">'
                   '<span aria-hidden="true" style="width:10px;height:10px;border-radius:2px;'
                   f'box-sizing:border-box;border:1px dashed {CONTROL_BORDER}"></span>'
                   'No current draft</span>')
    bars, described = [], []
    for title, key, no_status in BARS:
        counts = data[key]
        missing = total - sum(counts.values())
        shown = [(status, count) for status, count in counts.items() if count]
        parts_count = len(shown) + (missing > 0)
        segments, words = [], []
        for status, count in shown:
            tip = escape(f"{title}: {status_label(status)} {count} of {total}")
            text = count if segment_width(count, parts_count, total) >= LABEL_MIN_WIDTH else ""
            segments.append(
                f'<div title="{tip}" style="flex:{count} 1 0;min-width:0;overflow:hidden;'
                f'background:{COLOURS[status]};border-radius:3px;display:flex;'
                f'align-items:center;justify-content:center;color:{SEGMENT_TEXT};'
                f'font-weight:600;{MONO}">{text}</div>')
            words.append(f"{status_label(status)} {count}")
        if missing:
            # Projects without a status in this bar: a dashed outline, no status colour.
            tip = escape(f"{title}: {no_status} {missing} of {total}")
            segments.append(f'<div title="{tip}" style="flex:{missing} 1 0;min-width:0;'
                            f'box-sizing:border-box;border:1px dashed {CONTROL_BORDER};'
                            f'border-radius:3px"></div>')
            words.append(f"{no_status} {missing}")
        bars.append(f'<div style="margin-top:12px;color:{TEXT}">{escape(title)}</div>'
                    f'<div style="display:flex;gap:{BAR_GAP}px;height:{BAR_HEIGHT}px;'
                    f'margin-top:6px">{"".join(segments)}</div>')
        described.append(f"{title}: {', '.join(words) or 'none'}")
    projects = "project" if total == 1 else "projects"
    label = escape(f"Reported vs evidence, {total} {projects}. " + ". ".join(described) + ".")
    head = (f'<div style="font-weight:600;font-size:0.875rem">Reported vs evidence</div>'
            f'<div style="font-size:13px;{SECONDARY}">Number of projects per status, '
            f'<span style="{MONO}">{total}</span> in total</div>')
    return (f'<div>{head}<div role="img" aria-label="{label}" '
            f'style="font-size:13px;line-height:20px;margin-top:8px">'
            f'<div style="display:flex;gap:8px 16px;flex-wrap:wrap;{SECONDARY}">{legend}</div>'
            f'{"".join(bars)}</div></div>')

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
                    "project_name": item["project"]["project_name"],
                    "project_id": item["project"]["project_id"],
                    "status": status, "buffer_days": draft["buffer_days"],
                    "rationale": rationale, "source_id": draft["source_id"] or "None",
                    "quote_en": draft["quote_en"] or NO_TRANSLATION,
                    "run_id": item["run_id"], "model": item["model"]})
        sections.append({"title": title, "lines": lines, "empty": empty_text(statuses)})
    return {"sections": sections, "not_shown": len(states) - len(approved),
            "total": len(states), "coverage": coverage(states),
            "offline": any(item["model"] == NO_MODEL["offline"] for item in approved)}


def coverage(states):
    """How much of the portfolio the report covers: the projects per state of their latest
    run. The four counts add up to the total. Uploaded-letter runs are already left out by
    project_states."""
    counts = {state: 0 for state in ("approved", "pending", "rejected", "not_assessed")}
    for item in states:
        counts[item["state"]] += 1
    return {**counts, "total": len(states)}


CEO_INTRO = "Drafted by AI. A person approved each status."
COVERAGE_PARTS = (("pending", "Waiting for approval"), ("rejected", "Rejected"),
                  ("not_assessed", "Not assessed"))


def coverage_text(report):
    counts = report["coverage"]
    return f"Approved current status: {counts['approved']} of {counts['total']} projects"


def breakdown_text(report):
    counts = report["coverage"]
    if counts["approved"] == counts["total"]:
        return "Every project has an approved current status."
    return ", ".join(f"{label} {counts[key]}" for key, label in COVERAGE_PARTS)


def next_step(report):
    """The next step for the page, or None when every project has an approved status."""
    counts = report["coverage"]
    if counts["pending"]:
        return "Approve drafts on the Project review page."
    if counts["approved"] < counts["total"]:
        return "Assess the remaining projects on the Portfolio page."
    return None


def coverage_html(report):
    """The coverage block at the top of the CEO report: the approved share first, then the
    rest by state and the next step. Numbers use the code font; text inherits the theme
    colour, so no status colour is used. All text is escaped."""
    counts = report["coverage"]
    number = f'<span style="{MONO};font-weight:600">'
    head = (f'<div style="font-size:1.375rem;line-height:1.4">Approved current status: '
            f'{number}{counts["approved"]}</span> of {number}{counts["total"]}</span> '
            f'projects</div>')
    if counts["approved"] == counts["total"]:
        rest = escape(breakdown_text(report))
    else:
        rest = ", ".join(f'{escape(label)} <span style="{MONO}">{counts[key]}</span>'
                         for key, label in COVERAGE_PARTS)
    step = next_step(report)
    step = f'<div style="margin-top:4px;font-weight:500">{escape(step)}</div>' if step else ""
    return (f'<div style="padding:12px 16px;border-radius:6px;'
            f'border:{LINE}">'
            f'{head}<div style="margin-top:4px;{SECONDARY}">{rest}</div>{step}</div>')


def empty_text(statuses):
    """The one line shown for a report section without projects."""
    return f"No approved {' or '.join(status_label(s) for s in statuses)} projects."


def section_html(section):
    """The head of a CEO report section: the same bold label and a count in the code font
    for every section. An empty section adds one muted line under it. All text is
    escaped."""
    head = (f'<div style="display:flex;align-items:baseline;gap:12px">'
            f'<span style="font-weight:600">{escape(section["title"])}</span>'
            f'<span style="{MONO}">{len(section["lines"])}</span></div>')
    if section["lines"]:
        return head
    return f'{head}<div style="margin-top:4px;{SECONDARY}">{escape(section["empty"])}</div>'


def report_line_html(line):
    """The head of one CEO report line: chip, project, ID and buffer. IDs and the buffer use
    the code font with tabular figures. All text is escaped."""
    small = f"font-size:0.8125rem;{SECONDARY}"
    return (f'<div style="display:flex;align-items:center;gap:8px 12px;flex-wrap:wrap">'
            f'{chip_html(line["status"])}'
            f'<span style="font-weight:500">{escape(line["project_name"])}</span>'
            f'<span style="{MONO};{small}">{escape(line["project_id"])}</span>'
            f'<span style="{small}">Buffer</span>'
            f'<span style="{MONO}">{escape(buffer_text(line["buffer_days"]))}</span>'
            f'{late_html(line["buffer_days"])}</div>')


def source_html(source_id):
    """The source line of a CEO report entry, with the source ID in the code font."""
    return (f'<div><span style="font-size:0.8125rem;{SECONDARY}">Source</span> '
            f'<span style="{MONO}">{escape(source_id)}</span></div>')


AFTER_DEADLINE = "after the deadline"


def late_html(days):
    """A secondary note after a negative buffer, so "-20 days" is not read as a small
    margin. In brackets, as in the Markdown report. Empty for a buffer of 0 days or more,
    or an unknown one."""
    if days is None or days >= 0:
        return ""
    return f' <span style="font-size:0.8125rem;{SECONDARY}">({AFTER_DEADLINE})</span>'


def buffer_text(days):
    if days is None:
        return "unknown"
    return f"{days} day" if abs(days) == 1 else f"{days} days"


def footnote(report):
    return (f"{report['not_shown']} of {report['total']} projects are not shown because they "
            "have no approved current status.")


def markdown_text(text):
    """Escape text for Markdown, so a quote cannot add links, images or HTML."""
    return re.sub(r"([\\`*_\[\]<>|~$!#&])", r"\\\1", " ".join(str(text).split()))


def report_markdown(report, created_at):
    """The CEO report as Markdown. ai_generated marks the draft content, as in the decision
    log, because the rationales and translations can be AI output."""
    lines = ["---", "ai_generated: true", "approved_by_person: true",
             "data_label: synthetic", f"created_at: {created_at}", "---", "",
             "# Portfolio status report", "",
             f"SYNTHETIC data. {CEO_INTRO} Translations: {TRANSLATION_NOTE}", ""]
    if report["offline"]:
        lines += ["**OFFLINE TEST MODE:** some statuses were made without an AI model. Do not "
                  "use this report for decisions.", ""]
    lines += [f"**{coverage_text(report)}.** {breakdown_text(report).rstrip('.')}.", "",
              "Counts below include approved statuses only.", ""]
    lines += [f"- {s['title']}: {len(s['lines'])}" for s in report["sections"]]
    for section in report["sections"]:
        lines += ["", f"## {section['title']}", ""]
        if not section["lines"]:
            lines.append(section["empty"])
        for line in section["lines"]:
            lines += [
                f"- **{markdown_text(line['project'])}: {status_label(line['status'])}**, "
                f"buffer: {buffer_text(line['buffer_days'])}"
                + (f" ({AFTER_DEADLINE})" if (line["buffer_days"] or 0) < 0 else ""),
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
