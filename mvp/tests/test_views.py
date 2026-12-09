"""Tests for what the screens show, without Streamlit. All data here is synthetic."""
import re
import sqlite3
import tomllib
from types import SimpleNamespace

import pytest

from mvp.config import ROOT
from mvp.graph import NO_MODEL, ReviewError, WorkflowError
from mvp.rules import (DATE_CANCELLED, NEXT_CANCELLED, NEXT_NOT_CONFIRMED, NOT_CONFIRMED_YET,
                       PROVISIONAL_LATE, TWO_DATES, check_evidence)
from mvp.views import (COLOURS, CONTROL_BORDER, FOCUS, HAIRLINE, HIGHLIGHT_SHARE, LINE, MONO,
                       NEEDS_APPROVAL, NO_TRANSLATION, PAGE, PANEL, SECONDARY, SECONDARY_TEXT,
                       TEXT, TINT, mix, assess, ceo_report, chip_html, contrast, differs_html,
                       document_html, footnote, friendly_error, markdown_text,
                       missing_evidence, one_sentence, portfolio_html, portfolio_metrics,
                       portfolio_rows, project_states, report_markdown, what_the_llm_saw,
                       decision_rows, empty_text, facts_html, report_line_html,
                       review_title_html, gap_block_html, section_html, coverage_html, next_step,
                       reported_vs_evidence_html, CHART_MIN_WIDTH, LABEL_MIN_WIDTH,
                       SEGMENT_TEXT, segment_width, highlight_colour, evidence_options, gaps_first,
                       kpi_tiles, kpi_tiles_html, GAP_TILE_BORDER, TILES_NOTE,
                       document_meta_html, decision_log_html, muted_html, CEO_INTRO,
                       draft_option_text, latest_letter_checks, letter_check_html,
                       letter_checks_caption, upload_states)

MODEL = "openai:gpt-4o-mini"


def case(project_id, reported="GREEN"):
    return {"project": {"project_id": project_id, "project_name": f"Project {project_id}",
                        "reported_status": reported}, "documents": []}


def draft(status, buffer_days=None, rationale="The operator gives a date. More text.",
          source_id="MAIL-1", quote_en="Commissioning is on 4 October 2027."):
    return {"evidence_status": status, "buffer_days": buffer_days, "rationale": rationale,
            "source_id": source_id, "quote": "Zitat", "quote_en": quote_en}


def decision(project_id, status, buffer_days=None, choice="approve", day="2026-12-01",
             model=MODEL, **changes):
    return {**draft(status, buffer_days, **changes), "project_id": project_id,
            "run_id": f"{project_id}:{day}", "decision": choice, "model": model,
            "reviewer": "Invented Reviewer"}


def run(project_id, status="RED", day="2026-12-01", next_step="human_review"):
    return SimpleNamespace(
        run_id=f"{project_id}:{day}", next_step=next_step,
        values={"project": {"project_id": project_id}, "status": draft(status, -5),
                "run": {"model": MODEL}})


def states(ids, runs=(), decisions=()):
    return project_states({i: case(i) for i in ids}, runs, decisions)


# --- Colours ---

def test_dashboard_keeps_its_own_colours_and_app_colours_suit_the_dark_page():
    """The Tableau dashboard is drawn on white and keeps its own set; the app's set is tuned
    for the dark page. Neither is copied into the other."""
    source = (ROOT / "dashboard/build_dashboard.py").read_text(encoding="utf-8")
    assert 'RED, AMBER, GREEN = "#C0392B", "#E3A008", "#3C8D5A"' in source
    assert 'GREY = "#8A949B"' in source and 'BLUE = "#2B95FF"' in source
    assert not set(COLOURS.values()) & {"#C0392B", "#E3A008", "#3C8D5A", "#8A949B"}
    for colour in COLOURS.values():
        for surface in (PAGE, PANEL):
            assert contrast(colour, surface) >= 3, (colour, surface)  # dots, ring, row edge


def test_tokens_match_the_theme():
    with (ROOT / "mvp/.streamlit/config.toml").open("rb") as file:
        theme = tomllib.load(file)["theme"]
    assert (PAGE, PANEL, TEXT) == (theme["backgroundColor"],
                                   theme["secondaryBackgroundColor"], theme["textColor"])
    assert (CONTROL_BORDER, HAIRLINE) == (theme["borderColor"], theme["dataframeBorderColor"])


def test_grey_is_only_for_no_evidence_and_a_rejected_draft_has_no_colour_of_its_own():
    for status in COLOURS:
        assert (COLOURS["NO_EVIDENCE"] in chip_html(status)) is (status == "NO_EVIDENCE")
        rejected = chip_html(status, rejected=True)
        assert f"border:1px dashed {CONTROL_BORDER}" in rejected
        assert f"border:2px solid {COLOURS[status]}" in rejected  # the hollow ring
        assert f"color:{SECONDARY_TEXT}" in rejected and "background:" not in rejected
        assert [c for c in COLOURS.values() if c in rejected] == [COLOURS[status]]


@pytest.mark.parametrize("rejected", [False, True])
@pytest.mark.parametrize("status", COLOURS)
def test_every_chip_has_readable_text(status, rejected):
    html = chip_html(status, rejected)
    assert status.replace("_", " ") in html and ("(rejected)" in html) is rejected
    assert 'aria-hidden="true"' in html and "border-radius:4px" in html
    colour = COLOURS[status]
    if rejected:
        # No fill: the label and the dashed outline sit on the page or a panel.
        for surface in (PAGE, PANEL):
            assert contrast(SECONDARY_TEXT, surface) >= 4.5
            assert contrast(colour, surface) >= 3  # the ring
    else:
        chip = mix(colour, TINT, PANEL)
        assert f"background:{chip}" in html and f"color:{TEXT}" in html
        assert "width:8px;height:8px" in html and f"background:{colour}" in html
        assert contrast(TEXT, chip) >= 4.5
        assert contrast(colour, chip) >= 3  # the dot on its chip


def test_secondary_text_and_table_lines_use_the_tokens():
    for surface in (PAGE, PANEL):
        assert contrast(SECONDARY_TEXT, surface) >= 4.5  # headers, labels
    html = portfolio_html(portfolio_rows(states("A", [run("A")])))
    assert f"border-bottom:{LINE}" in html and SECONDARY in html
    assert "currentColor" not in html and "color-mix" not in html
    rest = html.replace(chip_html("GREEN"), "").replace(chip_html("RED"), "")
    assert set(re.findall(r"#[0-9A-Fa-f]{6}", rest)) <= {HAIRLINE, SECONDARY_TEXT,
                                                         COLOURS["RED"], FOCUS}


def test_a_current_gap_has_a_left_edge_in_the_evidence_colour():
    result = states("ABCDE", [run("A", "RED"), run("B", "GREEN"), run("C", "AMBER"),
                              run("D", "NO_EVIDENCE")], [decision("E", "RED", -5, "reject")])
    rows = portfolio_html(portfolio_rows(result)).split("<tr>")[2:]  # after the header row
    for row, status in zip(rows, ("RED", None, "AMBER", "NO_EVIDENCE", None)):
        first = row.split("</td>")[0]
        if status:
            assert f"box-shadow:inset 3px 0 0 {COLOURS[status]}" in first
            assert "differs" in row  # the words say it too
            assert contrast(COLOURS[status], "#2B2F35") >= 3  # on a raised (hover) row
        else:
            assert "box-shadow" not in row
    assert "differs" in rows[4]  # a rejected draft keeps the note but gets no edge



# --- Reported vs evidence chart ---

def chart_states():
    """Four synthetic projects: reported GREEN, GREEN, AMBER, RED; drafts RED, GREEN and
    NO_EVIDENCE; D has a rejected draft, so it has no current evidence."""
    cases = {pid: case(pid, reported) for pid, reported in
             (("A", "GREEN"), ("B", "GREEN"), ("C", "AMBER"), ("D", "RED"))}
    return project_states(cases, [run("A", "RED"), run("B", "GREEN"),
                                  run("C", "NO_EVIDENCE")],
                          [decision("D", "AMBER", 10, "reject")])


def segments(html, bar):
    """(status, count) per segment of one bar, from the tooltips, in drawing order."""
    return [(status, int(count)) for status, count in
            re.findall(rf'title="{bar}: (RED|AMBER|GREEN|NO EVIDENCE) (\d+) of \d+"', html)]


def test_chart_counts_projects_in_both_bars():
    html = reported_vs_evidence_html(chart_states())
    assert segments(html, "Reported by project managers") == [
        ("RED", 1), ("AMBER", 1), ("GREEN", 2)]
    assert segments(html, "Evidence found by the assistant") == [
        ("RED", 1), ("GREEN", 1), ("NO EVIDENCE", 1)]
    # The rejected draft is not current, so one project has no evidence status.
    assert 'title="Evidence found by the assistant: no current draft 1 of 4"' in html
    assert html.startswith('<div><div style="font-weight:600;font-size:0.875rem">Reported vs '
                           'evidence</div>')
    assert f'<span style="{MONO}">4</span> in total' in html
    assert ('<div role="img" aria-label="Reported vs evidence, 4 projects. '
            'Reported by project managers: RED 1, AMBER 1, GREEN 2. Evidence '
            'found by the assistant: RED 1, GREEN 1, NO EVIDENCE 1, no current '
            'draft 1."') in html
    assert "<svg" not in html  # st.html removes SVG


def test_chart_keeps_the_fixed_order_and_status_colours():
    html = reported_vs_evidence_html(chart_states())
    legend = re.findall(r'background:(#[0-9A-F]{6})"></span>([A-Z ]+)</span>', html)
    assert legend == [(COLOURS[s], s.replace("_", " ")) for s in COLOURS]
    assert html.index("Reported by project managers") < html.index(
        "Evidence found by the assistant")
    bar = html[html.index("Evidence found by the assistant</div>"):]
    assert re.findall(r"background:(#[0-9A-F]{6});border-radius:3px", bar) == [
        COLOURS["RED"], COLOURS["GREEN"], COLOURS["NO_EVIDENCE"]]
    assert "gap:2px;height:22px" in html and "font-size:13px" in html


def test_legend_names_the_no_current_draft_remainder_only_when_there_is_one():
    item = f"border:1px dashed {CONTROL_BORDER}\"></span>No current draft</span>"
    with_rest = reported_vs_evidence_html(chart_states())  # D's draft was rejected
    assert with_rest.count(item) == 1
    assert with_rest.index("NO EVIDENCE</span>") < with_rest.index(item)  # after NO EVIDENCE
    complete = reported_vs_evidence_html(states("AB", [run("A", "RED"), run("B", "GREEN")]))
    assert "No current draft" not in complete and "no current draft" not in complete


def test_no_evidence_is_never_in_the_reported_bar():
    html = reported_vs_evidence_html(chart_states())
    assert not any(s == "NO EVIDENCE" for s, _ in segments(html, "Reported by project managers"))


def test_counts_are_written_only_in_segments_of_at_least_14_px():
    # At the narrowest chart width, 1 of 60 projects is about 12 px wide: no label.
    cases = {f"P{i:02}": case(f"P{i:02}", "RED" if i == 0 else "GREEN") for i in range(60)}
    html = reported_vs_evidence_html(project_states(cases, [], []))
    assert segment_width(1, 3, 60) < LABEL_MIN_WIDTH <= segment_width(59, 3, 60)
    counts = re.findall(rf"color:{SEGMENT_TEXT};[^>]*>(\d*)</div>", html)
    assert counts == ["", "59"]  # the RED segment keeps its tooltip but has no label
    assert 'title="Reported by project managers: RED 1 of 60"' in html
    assert CHART_MIN_WIDTH == 720
    for status in COLOURS:
        assert contrast(SEGMENT_TEXT, COLOURS[status]) >= 4.5


def test_segments_share_the_bar_by_count():
    html = reported_vs_evidence_html(chart_states())
    bar = html[html.index("Reported by project managers</div>"):
               html.index("Evidence found by the assistant</div>")]
    assert re.findall(r"flex:(\d+) 1 0", bar) == ["1", "1", "2"]
    evidence = html[html.index("Evidence found by the assistant</div>"):]
    assert re.findall(r"flex:(\d+) 1 0", evidence) == ["1", "1", "1", "1"]  # + no draft


def test_chart_escapes_and_ignores_unknown_text():
    cases = {"A": case("A", '<script>alert(1)</script>')}
    cases["A"]["project"]["project_name"] = "<img src=x onerror=alert(1)>"
    html = reported_vs_evidence_html(project_states(cases, [run("A", "RED")], []))
    assert "<script" not in html and "<img" not in html and "onerror" not in html
    assert segments(html, "Reported by project managers") == []  # unknown status: no segment
    assert "Reported by project managers: no reported status 1" in html
    assert "Reported vs evidence, 1 project." in html

# --- Documents ---

def test_quote_is_highlighted_in_the_full_document():
    html, found = document_html("Vorher.\nDie Inbetriebnahme\n ist am 4. Oktober. Danach.",
                                "Die Inbetriebnahme ist am 4. Oktober.")
    assert found
    assert html.count("<mark") == 1
    assert "Vorher." in html and "Danach." in html
    assert "Die Inbetriebnahme\n ist am 4. Oktober.</mark>" in html


@pytest.mark.parametrize("status", COLOURS)
def test_quote_highlight_uses_the_evidence_colour_and_stays_readable(status):
    html, _ = document_html("Am 4. Oktober.", "Am 4. Oktober.", status)
    background = highlight_colour(status)
    assert background == mix(COLOURS[status], HIGHLIGHT_SHARE, PAGE)
    assert contrast(COLOURS[status], background) >= 3  # the underline on the highlight
    assert f"background:{background};color:{TEXT}" in html
    assert f"underline 2px {COLOURS[status]}" in html  # not the tint alone
    assert "#FFF1A8" not in html
    assert contrast(TEXT, background) >= 4.5
    for surface in (PAGE, PANEL):
        assert contrast(COLOURS[status], surface) >= 3  # the underline


@pytest.mark.parametrize("quote", [None, "", "  ", "Not in the text", "4. Oktober"])
def test_missing_quote_is_not_highlighted(quote):
    html, found = document_html("Am 14. Oktober 2027.", quote)
    assert (found, "<mark" in html) == (False, False)
    assert "Am 14. Oktober 2027." in html


def test_documents_cannot_add_html():
    attack = '<img src="https://example.com/x" onerror="alert(1)"><script>x</script>'
    for quote in (None, attack):
        html, found = document_html(f"A {attack} B", quote)
        assert found is (quote is not None)
        assert "<img" not in html and "<script" not in html
        assert "&lt;img" in html


@pytest.mark.parametrize("summary, backend, expected", [
    ({"applied": False}, "live", "no placeholders: redaction is off"),
    ({"applied": False}, "offline", "No AI model was used"),
    ({"applied": False}, "unavailable", "did not return an answer"),
    ({"applied": True, "counts": {"PERSON": 3, "EMAIL": 2}}, "live", "2 EMAIL, 3 PERSON"),
    ({"applied": True, "counts": {}}, "live", "0 found"),
])
def test_caption_says_what_the_llm_saw(summary, backend, expected):
    assert expected in what_the_llm_saw(summary, backend)


# --- Projects ---

def test_each_review_state_is_shown():
    result = states("ABCD", [run("B")], [decision("C", "GREEN", 95),
                                         decision("D", "RED", -5, "reject")])
    assert [item["state"] for item in result] == [
        "not_assessed", "pending", "approved", "rejected"]
    rows = portfolio_rows(result)
    assert (rows[0]["Evidence status"], rows[0]["Buffer (days)"]) == (
        muted_html("Not assessed"), "")
    assert rows[0]["Source"] == ""  # nothing to review yet
    assert rows[1]["Approval"] == NEEDS_APPROVAL  # needs a person: normal text
    # Decided or not assessed: secondary text, so the open drafts stand out.
    assert [rows[i]["Approval"] for i in (0, 2, 3)] == [
        muted_html("Not assessed"), muted_html("Approved"), muted_html("Rejected")]
    # Reported GREEN, evidence RED: the chip is followed by the "differs" note.
    assert rows[1]["Evidence status"] == chip_html("RED") + differs_html()
    assert rows[2]["Evidence status"] == chip_html("GREEN")  # reported GREEN: no note
    assert NEEDS_APPROVAL not in rows[2]["Approval"] + rows[3]["Approval"]
    # A rejected chip may wrap before "(rejected)", so the table fits at 1366 px, and
    # "differs" may then go under it instead of into the next column.
    assert rows[3]["Evidence status"] == ('<span style="white-space:normal">'
                                          + chip_html("RED", rejected=True, wrap=True)
                                          + differs_html() + "</span>")


def test_portfolio_table_escapes_everything_except_the_chips():
    cases = {"A": case("A")}
    cases["A"]["project"]["project_name"] = "<script>x</script>"
    html = portfolio_html(portfolio_rows(project_states(cases, [run("A")], [])))
    assert "<script" not in html and "&lt;script&gt;" in html
    assert chip_html("RED") in html
    assert html.count('scope="col"') == 7


def test_source_is_plain_text_and_open_evidence_lists_drafts_gaps_first():
    cases = {pid: case(pid) for pid in "ABC"}
    result = project_states(cases, [run("A", "GREEN"), run("B", "RED")], [])
    rows = portfolio_rows(result)
    assert [row["Source"] for row in rows] == ["MAIL-1", "MAIL-1", ""]
    html = portfolio_html(rows)
    assert "<a " not in html and "href" not in html  # a link would reload the page
    # Only projects with a draft, gaps first (B: reported GREEN, evidence RED).
    assert evidence_options(result) == [("B:2026-12-01", "Project B (B)"),
                                        ("A:2026-12-01", "Project A (A)")]
    assert evidence_options(states("AB")) == []
    # Approval may wrap, so the table fits the main column at 1280 px.
    cell = re.search(r'<td style="([^"]*)">AI-drafted', html).group(1)
    assert "nowrap" not in cell


def upload(project_id, status, state="pending", stamp="20261201T100000", name=None):
    """A letter check in the form of upload_states."""
    project = case(project_id)["project"]
    if name:
        project = {**project, "project_name": name}
    return {"project": project, "run_id": f"{project_id}:UPLOAD-{stamp}", "state": state,
            "draft": draft(status, -5), "model": MODEL}


def test_latest_letter_check_per_project_is_the_newest():
    cases = {pid: case(pid) for pid in "AB"}
    def letter_run(project_id, stamp, status):
        return SimpleNamespace(
            run_id=f"{project_id}:UPLOAD-{stamp}", next_step="human_review",
            values={"project": {"project_id": project_id}, "status": draft(status, -5),
                    "run": {"model": MODEL}})
    letters = upload_states(cases, [letter_run("A", "20261201T090000", "AMBER"),
                                    letter_run("A", "20261202T090000", "RED"),
                                    letter_run("B", "20261201T120000", "GREEN")], [])
    latest = latest_letter_checks(letters)
    assert latest["A"]["run_id"] == "A:UPLOAD-20261202T090000"
    assert latest["B"]["draft"]["evidence_status"] == "GREEN"
    assert latest_letter_checks([]) == {}


def test_letter_check_cell():
    cell = letter_check_html(upload("A", "NO_EVIDENCE"))
    assert "NO EVIDENCE" in cell and "NO_EVIDENCE" not in cell
    assert cell.startswith(chip_html("NO_EVIDENCE", wrap=True))
    assert "white-space:normal" in cell  # the chip may break, so the column stays narrow
    assert f"{NEEDS_APPROVAL}</div>" in cell and "0.8125rem" in cell and SECONDARY in cell
    rejected = letter_check_html(upload("A", "RED", "rejected"))
    assert rejected.startswith(chip_html("RED", rejected=True, wrap=True))
    assert "dashed" in rejected and "RED (rejected)" in rejected
    assert rejected == chip_html("RED", rejected=True, wrap=True)  # no label under the chip
    assert letter_check_html(None) == ""


def test_letter_check_cell_and_labels_escape_the_project_name():
    item = upload("A", "RED", name="<b>Aster</b> & Co")
    assert "<b>" not in letter_check_html(item)
    rows = portfolio_rows(states("A"))
    rows[0]["Letter check"] = letter_check_html(item)
    html = portfolio_html(rows)
    assert "<b>" not in html and "Letter check</th>" in html
    assert draft_option_text(item) == "<b>Aster</b> & Co (A), uploaded letter UPLOAD-20261201T100000"
    caption = letter_checks_caption(
        project_states({"A": item | {"documents": []}}, [run("A", "GREEN")], []),
        {"A": item})
    assert caption.endswith("1 letter check differs from the current assessment: <b>Aster</b> & Co.")


def test_letter_checks_caption_counts_projects_that_differ():
    current = states("ABCD", [run("A", "GREEN"), run("B", "RED"), run("C", "GREEN")])
    note = "Letter checks are separate drafts and do not change the CEO report."
    same = {"B": upload("B", "RED")}
    assert letter_checks_caption(current, same) == note
    latest = {"A": upload("A", "RED"), "B": upload("B", "AMBER"),
              "C": upload("C", "RED", "rejected"),   # rejected: not current
              "D": upload("D", "RED")}               # no regular draft to differ from
    assert letter_checks_caption(current, latest) == (
        f"{note} 2 letter checks differ from the current assessment: Project A, Project B.")
    # The option labels on both pages come from one function, without a status.
    assert draft_option_text(current[0]) == "Project A (A)"
    assert draft_option_text(latest["A"]) == "Project A (A), uploaded letter UPLOAD-20261201T100000"


def test_gaps_come_first_in_the_fixed_status_order():
    cases = {pid: case(pid, reported) for pid, reported in (
        ("A", "GREEN"), ("B", "GREEN"), ("C", "AMBER"), ("D", "GREEN"), ("E", "GREEN"),
        ("F", "GREEN"))}
    result = project_states(cases, [run("A", "GREEN"), run("B", "NO_EVIDENCE"),
                                    run("C", "RED"), run("D", "AMBER"), run("E", "RED")],
                            [decision("F", "RED", -5, "reject")])
    # Gaps: RED (C, E), AMBER (D), NO EVIDENCE (B); then A (no gap) and F (rejected).
    assert [item["project"]["project_id"] for item in gaps_first(result)] == [
        "C", "E", "D", "B", "A", "F"]
    assert gaps_first(states("BA")) == states("BA")  # nothing assessed: order unchanged


def test_ids_and_buffer_days_use_the_code_font_and_numbers_align_right():
    html = portfolio_html(portfolio_rows(states("A", [run("A")])))
    cells = re.findall(r"<td style=\"([^\"]*)\">([^<]*)</td>", html)
    styles = {value: style for style, value in cells}
    assert MONO in styles["A"] and MONO in styles["-5"]  # the ID and the buffer days
    assert "text-align:right" in styles["-5"] and "text-align:left" in styles["A"]
    assert MONO not in styles["Project A"]


def test_tiles_count_projects_and_leave_out_rejected_drafts():
    cases = {"A": case("A"), "B": case("B", "AMBER"), "C": case("C"), "D": case("D"),
             "E": case("E"), "F": case("F")}
    result = project_states(cases, [run("A", "RED"), run("B", "RED"), run("C", "NO_EVIDENCE")],
                            [decision("D", "GREEN", 95), decision("E", "RED", -5, "reject"),
                             decision("F", "AMBER", 40)])
    assert portfolio_metrics(result) == {
        "assessed": 5, "total": 6,  # E is rejected
        "reported_green_evidence_red": 1,  # A; B was reported AMBER; E is rejected
        "at_risk": 3, "no_evidence": 1, "on_track": 1}
    assert portfolio_metrics(states("AB"))["assessed"] == 0  # no tiles before a draft


def tile_states():
    """Six synthetic projects: A reported GREEN with evidence RED, B reported AMBER with
    RED, C NO_EVIDENCE, D GREEN (approved), E RED but rejected, F AMBER (approved)."""
    cases = {"A": case("A"), "B": case("B", "AMBER"), "C": case("C"), "D": case("D"),
             "E": case("E"), "F": case("F")}
    return project_states(cases, [run("A", "RED"), run("B", "RED"), run("C", "NO_EVIDENCE")],
                          [decision("D", "GREEN", 95), decision("E", "RED", -5, "reject"),
                           decision("F", "AMBER", 40)])


def tile_parts(html):
    """(label, number) for each tile, from the <dt> and the first <dd>."""
    return re.findall(r"<dt [^>]*>([^<]*)</dt><dd [^>]*>(\d+)</dd>", html)


def test_kpi_tiles_keep_the_counts_and_order_of_the_portfolio_metrics():
    html = kpi_tiles_html(tile_states())
    assert tile_parts(html) == [("Reported GREEN, evidence RED", "1"),
                                ("At risk (RED or AMBER)", "3"), ("No evidence", "1"),
                                ("On track", "1")]
    assert html.count("<dl") == 1 and html.count("<dt") == 4  # label and number together
    assert html.count(TILES_NOTE) == 1  # said once, under the tiles
    assert "rejected drafts are not counted" not in html.lower().replace(TILES_NOTE.lower(), "")
    # Each former help text survives as a footnote or a title.
    assert html.count(' title="') == 4 and "Read the grid operator e-mails" in html
    assert "grid-template-columns:repeat(4" in html and "max-width:1099px" in html
    assert "repeat(2" in html
    assert "st-emotion-cache" not in html and "data-testid" not in html  # our own classes


def test_only_the_gap_tile_has_a_status_colour():
    html = kpi_tiles_html(tile_states())
    tiles = html.split("<div title=")[1:]
    assert len(tiles) == 4
    first, rest = tiles[0], "".join(tiles[1:])
    assert f"border:1px solid {GAP_TILE_BORDER}" in first
    assert GAP_TILE_BORDER == mix(COLOURS["RED"], 75, HAIRLINE)
    assert chip_html("GREEN") + "<span>to</span>" + chip_html("RED") in first
    assert "review these first" in first
    assert rest.count(f"border:1px solid {HAIRLINE}") == 3
    assert not [c for c in (*COLOURS.values(), GAP_TILE_BORDER) if c in rest]
    assert f"font-size:30px" in html and MONO in html and f"background:{PANEL}" in html


def test_kpi_tile_text_is_readable():
    # Label and footnote in secondary text, number in the text colour, all on the panel.
    for colour in (SECONDARY_TEXT, TEXT):
        assert contrast(colour, PANEL) >= 4.5
    for status in ("GREEN", "RED"):  # the chips in the gap footnote
        assert contrast(TEXT, mix(COLOURS[status], TINT, PANEL)) >= 4.5
    # The red border of the gap tile: 3:1 on the page around it and the panel inside it.
    for surface in (PAGE, PANEL):
        assert contrast(GAP_TILE_BORDER, surface) >= 3, surface


def test_kpi_tiles_escape_and_count_projects_not_people():
    cases = {"A": case("A")}
    cases["A"]["project"]["project_name"] = "<script>x</script>"
    result = project_states(cases, [run("A", "RED")], [{**decision("A", "RED", -5),
                                                        "reviewer": "<b>Someone</b>"}])
    html = kpi_tiles_html(result)
    assert "<script" not in html and "Someone" not in html and "Project A" not in html
    assert [count for _, count, _, _ in kpi_tiles(result)] == [1, 1, 0, 0]


def test_document_meta_line_uses_the_code_font_for_id_and_date():
    html = document_meta_html({"source_id": "MAIL-<1>", "date": "2026-11-26",
                               "type": "grid operator correspondence"})
    assert f'<span style="{MONO}">MAIL-&lt;1&gt;</span>' in html
    assert f'<span style="{MONO}">2026-11-26</span>' in html
    assert f'<span style="{SECONDARY}">grid operator correspondence</span>' in html
    assert "|" not in html


def test_decision_log_keeps_short_values_on_one_line():
    rows = decision_rows([{**decision("A", "RED", -5), "comment": "Checked",
                           "decided_at": "2026-12-01T10:00:00+00:00"}], {"A": "Project A"})
    html = decision_log_html(rows)
    heads = {name: style for style, name in
             re.findall(r'<th scope="col" style="([^"]*)">([^<]*)</th>', html)}
    for name in ("Decided (UTC)", "Project", "Evidence status", "Decision", "Reviewer"):
        assert "white-space:nowrap" in heads[name], name
    assert "white-space:nowrap" not in heads["Comment"]  # free text may wrap


def test_ceo_report_intro_is_the_same_in_the_app_and_the_download():
    assert CEO_INTRO == "Drafted by AI. A person approved each status."
    assert CEO_INTRO in report_markdown(ceo_report(states("A")), "2026-12-07T00:00:00+00:00")


@pytest.mark.parametrize("newer, expected", [
    ({"runs": [run("A", day="2026-12-02")]}, "pending"),
    ({"runs": [run("A", day="2026-12-02", next_step="record_decision")]}, "pending"),
    ({"decisions": [decision("A", "RED", -5, "reject", "2026-12-02")]}, "rejected"),
])
def test_older_approval_is_not_current_after_a_newer_draft(newer, expected):
    approved = decision("A", "GREEN", 95)
    result = states("A", newer.get("runs", []), [approved, *newer.get("decisions", [])])
    assert result[0]["state"] == expected
    assert all(not section["lines"] for section in ceo_report(result)["sections"])


def test_order_of_the_records_does_not_matter():
    records = [decision("A", "RED", -5, day="2026-12-10"), decision("A", "GREEN", 95)]
    for order in (records, records[::-1]):
        assert states("A", [], order)[0]["draft"]["evidence_status"] == "RED"


def test_saved_decision_replaces_the_run_with_the_same_id():
    result = states("A", [run("A", next_step="record_decision")], [decision("A", "RED", -5)])
    assert result[0]["state"] == "approved"


# --- CEO report ---

def example_report():
    return ceo_report(states("ABCDEFGH", [run("G")], [
        decision("A", "GREEN", 120), decision("B", "AMBER", 40), decision("C", "RED", 20),
        decision("D", "RED", -30),
        decision("E", "NO_EVIDENCE", rationale="No commissioning date in the evidence",
                 source_id=None, quote_en=None),
        decision("F", "RED", -90, "reject")]))


def test_report_sections_and_their_order():
    sections = example_report()["sections"]
    assert [s["title"] for s in sections] == [
        "At risk", "No evidence", "On track"]
    assert [(x["status"], x["buffer_days"]) for x in sections[0]["lines"]] == [
        ("RED", -30), ("RED", 20), ("AMBER", 40)]
    assert [len(s["lines"]) for s in sections] == [3, 1, 1]


def test_report_lines_have_the_required_content():
    sections = example_report()["sections"]
    assert sections[2]["lines"][0] == {
        "project": "Project A (A)", "project_name": "Project A", "project_id": "A",
        "status": "GREEN", "buffer_days": 120,
        "rationale": "The operator gives a date.", "source_id": "MAIL-1",
        "quote_en": "Commissioning is on 4 October 2027.", "run_id": "A:2026-12-01",
        "model": MODEL}
    missing = sections[1]["lines"][0]
    assert missing["rationale"].startswith("The grid operator has not given a date")
    assert (missing["source_id"], missing["quote_en"]) == ("None", NO_TRANSLATION)


def test_projects_without_an_approval_are_only_counted():
    report = example_report()
    text = report_markdown(report, "2026-12-01T10:00:00+00:00")
    assert footnote(report).startswith("3 of 8 projects")  # rejected, pending, not assessed
    assert text.rstrip().endswith(f"_{footnote(report)}_")
    for project_id in "FGH":
        assert f"Project {project_id}" not in text


def test_coverage_counts_every_project_once():
    report = example_report()  # A-E approved, F rejected, G pending, H not assessed
    assert report["coverage"] == {"approved": 5, "pending": 1, "rejected": 1,
                                  "not_assessed": 1, "total": 8}
    counts = report["coverage"]
    assert sum(counts[k] for k in ("approved", "pending", "rejected", "not_assessed")) == 8


def test_pending_newer_run_moves_the_project_from_approved_to_pending():
    result = states("AB", [run("A", day="2026-12-02")],
                    [decision("A", "GREEN", 95), decision("B", "RED", -5, "reject")])
    assert ceo_report(result)["coverage"] == {"approved": 0, "pending": 1, "rejected": 1,
                                              "not_assessed": 0, "total": 2}


def test_uploaded_letter_runs_do_not_change_the_coverage():
    upload = decision("A", "RED", -5, day="UPLOAD-1:2026-12-02")  # run A:UPLOAD-1:...
    result = states("A", [], [decision("A", "GREEN", 95), upload])
    assert ceo_report(result)["coverage"]["approved"] == 1


@pytest.mark.parametrize("decisions, runs, step", [
    ([], [run("A")], "Approve drafts on the Project review page."),
    ([decision("A", "RED", -5, "reject")], [], "Assess the remaining projects"),
    ([decision("A", "GREEN", 95)], [], None),
])
def test_next_step_depends_on_what_is_missing(decisions, runs, step):
    report = ceo_report(states("A", runs, decisions))
    if step is None:
        assert next_step(report) is None
        assert "Every project has an approved current status." in coverage_html(report)
    else:
        assert next_step(report).startswith(step)
        assert step in coverage_html(report)


def test_coverage_block_uses_the_code_font_and_no_status_colour():
    html = coverage_html(example_report())
    assert f'<span style="{MONO};font-weight:600">5</span> of ' in html
    assert f'Waiting for approval <span style="{MONO}">1</span>' in html
    assert not any(colour in html for colour in COLOURS.values())


def test_markdown_report_opens_with_the_coverage():
    text = report_markdown(example_report(), "2026-12-01T10:00:00+00:00")
    line = ("**Approved current status: 5 of 8 projects.** Waiting for approval 1, "
            "Rejected 1, Not assessed 1.")
    assert line in text
    assert "Counts below include approved statuses only." in text
    assert text.index(line) < text.index("- At risk: 3") < text.index("## At risk")
    assert text.startswith("---\nai_generated: true\n")  # the front matter stays first


def test_markdown_report_is_marked_and_has_no_reviewer():
    text = report_markdown(example_report(), "2026-12-01T10:00:00+00:00")
    assert text.startswith("---\nai_generated: true\n")
    assert "data_label: synthetic" in text
    assert "Run: A:2026-12-01; model: openai:gpt-4o-mini" in text
    assert "buffer: -30 days" in text and "buffer: unknown" in text
    assert "Invented Reviewer" not in text
    assert "OFFLINE TEST MODE" not in text
    positions = [text.index(f"## {title}") for title in (
        "At risk", "No evidence", "On track")]
    assert positions == sorted(positions)


def test_offline_statuses_are_marked_in_the_report():
    report = ceo_report(states("A", [], [decision("A", "GREEN", 95,
                                                  model=NO_MODEL["offline"])]))
    assert report["offline"] is True
    assert "**OFFLINE TEST MODE:**" in report_markdown(report, "now")


def test_report_text_cannot_add_markdown_or_html():
    attack = "![x](https://example.com) <b>hi</b>\n# Title | `code`"
    text = markdown_text(attack)
    assert "\n" not in text
    for unescaped in (r"(?<!\\)!", r"(?<!\\)\[", r"(?<!\\)<", r"(?<!\\)#", r"(?<!\\)`"):
        assert not re.search(unescaped, text)


def test_unavailable_ai_is_not_reported_as_a_missing_date():
    # The rules return the same rationale in both cases, so only the model tells them apart.
    result = check_evidence({"deadline": "2027-12-01"}, [], {"evidence_type": "none"})
    assert missing_evidence(result["rationale"], MODEL).startswith("The grid operator has not")
    unavailable = missing_evidence(result["rationale"], NO_MODEL["unavailable"])
    assert "not checked" in unavailable and "grid operator" not in unavailable


def test_failed_check_is_explained():
    text = missing_evidence("MAIL-3 may be newer and also mentions commissioning", MODEL)
    assert text.startswith("The evidence needs to be checked: MAIL-3")


@pytest.mark.parametrize("reason", [
    TWO_DATES, DATE_CANCELLED, NOT_CONFIRMED_YET, NEXT_CANCELLED, NEXT_NOT_CONFIRMED,
    PROVISIONAL_LATE,
    check_evidence({"deadline": "2027-12-01", "planned_commissioning_date": "2027-06-01"}, [
        {"source_id": f"M-{n}", "type": "grid operator correspondence", "date": "2026-11-26",
         "text": "Die Inbetriebnahme ist am 4. Oktober 2027."} for n in (1, 2)],
        {"evidence_type": "explicit_date", "commissioning_date": "2027-10-04", "source_id": "M-1",
         "quote": "Die Inbetriebnahme ist am 4. Oktober 2027."})["check_message"],
])
def test_review_page_shows_the_whole_reason(reason):
    # The page shows one sentence, so every reason from the rules is one sentence.
    assert missing_evidence(reason, MODEL) == f"The evidence needs to be checked: {reason}"


@pytest.mark.parametrize("text, expected", [
    ("One. Two.", "One."), ("Am 4. Oktober 2027. Danach.", "Am 4. Oktober 2027."),
    ("No full stop", "No full stop"), ("", ""), (None, ""),
])
def test_one_sentence(text, expected):
    assert one_sentence(text) == expected


# --- Errors ---

@pytest.mark.parametrize("error, expected", [
    (ReviewError("Enter your name to record the decision"),
     "Enter your name to record the decision."),
    (WorkflowError("Unknown project: X"), "Unknown project: X."),
    (sqlite3.OperationalError("secret path"), "database"),
    (PermissionError("secret path"), "file"),
    (ValueError("secret text"), "Something went wrong"),
])
def test_errors_are_in_plain_english_without_details(error, expected):
    message = friendly_error(error)
    assert expected in message
    assert "secret" not in message and "Error" not in message


def test_one_failed_project_does_not_stop_the_others():
    def start(project_id):
        if project_id == "B":
            raise RuntimeError("secret text")
        backend = "unavailable" if project_id == "C" else "live"
        return SimpleNamespace(is_open=True, values={"run": {"backend": backend}})

    progress = []
    problems = assess(SimpleNamespace(start=start), list("ABCD"),
                      lambda *values: progress.append(values))
    assert [project_id for project_id, _ in problems] == ["B", "C"]
    assert "secret" not in problems[0][1]
    assert "unavailable" in problems[1][1]
    assert progress == [(0, 4, "A"), (1, 4, "B"), (2, 4, "C"), (3, 4, "D"), (4, 4, None)]


@pytest.mark.parametrize("reported, status, rejected, edge", [
    ("GREEN", "RED", False, "RED"), ("GREEN", "NO_EVIDENCE", False, "NO_EVIDENCE"),
    ("GREEN", "GREEN", False, None), ("GREEN", "RED", True, None)])
def test_gap_block_shows_both_statuses_and_marks_a_current_gap(reported, status, rejected, edge):
    project = {"project_name": "Project A", "project_id": "A", "reported_status": reported}
    html = gap_block_html(project, status, rejected, 5)
    assert html.index("Reported") < html.index(chip_html(reported, large=True))
    assert chip_html(status, rejected, large=True) in html[html.index("Evidence"):]
    assert "Buffer" in html and "5 days" in html and f"background:{PANEL}" in html
    if edge:
        assert f"box-shadow:inset 3px 0 0 {COLOURS[edge]}" in html
        assert contrast(COLOURS[edge], PANEL) >= 3
    else:
        assert "box-shadow" not in html  # no gap, or a rejected draft is not current


def test_review_and_report_html_escape_text_and_use_the_code_font_for_values():
    evil = "<b>x</b>"
    project = {"project_name": evil, "project_id": "SYN2-01", "reported_status": "GREEN"}
    header = review_title_html(project, NEEDS_APPROVAL)
    assert evil not in header and "&lt;b&gt;" in header and NEEDS_APPROVAL in header
    gap = gap_block_html(project, "RED", False, -30)
    assert evil not in gap and f'<span style="{MONO};font-size:1.25rem;line-height:32px">-30 days' in gap
    facts = facts_html({"Buffer": "-30 days", "Deadline (synthetic)": evil})
    assert evil not in facts and f'<div style="{MONO}">-30 days</div>' in facts
    line = report_line_html({"status": "AMBER", "project_name": evil, "project_id": "SYN2-02",
                             "buffer_days": 5})
    assert evil not in line and f'<span style="{MONO}">5 days</span>' in line


def test_empty_report_section_is_one_line():
    assert empty_text(("RED", "AMBER")) == "No approved RED or AMBER projects."
    assert empty_text(("NO_EVIDENCE",)) == "No approved NO EVIDENCE projects."


def test_report_sections_share_one_head_with_a_count_in_the_code_font():
    empty = {"title": "At risk", "lines": [], "empty": "No approved RED or AMBER projects."}
    full = {"title": "On track", "lines": [{}], "empty": "No approved GREEN projects."}
    assert '<span style="font-weight:600">At risk</span>' in section_html(empty)
    assert f'<span style="{MONO}">0</span>' in section_html(empty)
    assert "No approved RED or AMBER projects." in section_html(empty)
    assert f'<span style="{MONO}">1</span>' in section_html(full)
    assert "No approved" not in section_html(full)
    assert "&lt;b&gt;" in section_html({**empty, "title": "<b>"})


def test_decision_log_rows_are_short_and_newest_first():
    base = {"evidence_status": "RED", "reviewer": "Invented Reviewer", "comment": None}
    records = [{**base, "project_id": "A", "decision": "reject",
                "decided_at": "2026-12-03T18:05:41.123+00:00"},
               {**base, "project_id": "B", "decision": "approve",
                "decided_at": "2026-12-03T18:07:02.500+00:00"}]
    rows = decision_rows(records, {"A": "Project A"})
    assert list(rows[0]) == ["Decided (UTC)", "Project", "ID", "Evidence status", "Decision",
                             "Reviewer", "Comment"]
    assert [(r["Decided (UTC)"], r["Project"], r["Decision"]) for r in rows] == [
        ("2026-12-03 18:07", "B", "Approved"), ("2026-12-03 18:05", "Project A", "Rejected")]
    assert "RED (rejected)" in rows[1]["Evidence status"] and rows[1]["Comment"] == ""


# --- Provisional date after the deadline (Project review) ---

LETTER_TEXT = ("Sehr geehrte Damen und Herren,\n\nnach der aktuellen Planung ist die Inbetriebnahme "
               "für den 15. Juli 2027 vorgesehen. Dieser Termin ist vorläufig.\n<script>x</script>")
DATE_QUOTE = "nach der aktuellen Planung ist die Inbetriebnahme für den 15. Juli 2027 vorgesehen."
QUALIFIER_SENTENCE = "Dieser Termin ist vorläufig."


def test_document_html_highlights_several_phrases():
    html, found = document_html(LETTER_TEXT, [DATE_QUOTE, QUALIFIER_SENTENCE], "NO_EVIDENCE")
    assert found is True and html.count("<mark") == 2
    assert "<script>" not in html and "&lt;script&gt;" in html
    _, found = document_html(LETTER_TEXT, [DATE_QUOTE, "Not in the letter."], "NO_EVIDENCE")
    assert found is False  # True only if every phrase is found


def test_document_html_with_one_string_is_unchanged():
    one = document_html(LETTER_TEXT, DATE_QUOTE, "RED")
    assert one[1] is True and one[0].count("<mark") == 1
    assert document_html(LETTER_TEXT, [DATE_QUOTE], "RED") == one
    assert document_html(LETTER_TEXT, None) == document_html(LETTER_TEXT)


PROVISIONAL = {"source_id": "UPLOAD-20261208T100000000Z", "source_date": "2026-12-08",
               "quote": DATE_QUOTE, "quote_en": None, "qualifier": QUALIFIER_SENTENCE,
               "provisional_date": "2027-07-15", "deadline": "2027-05-19",
               "days_after_deadline": 57}


def test_provisional_facts_give_the_copy_of_the_block():
    from mvp.views import provisional_facts  # added in step 2/3
    texts = provisional_facts(PROVISIONAL)
    assert texts["title"] == "Provisional date after the deadline"
    assert texts["explanation"] == ("The grid operator has not confirmed this date yet, so it "
                                    "does not set a colour.")
    assert texts["facts"] == {"Deadline (synthetic)": "2027-05-19",
                              "Provisional date (grid operator)": "2027-07-15",
                              "After the deadline": "57 days"}
    assert texts["consequence"] == ("If the grid operator confirms this date, commissioning "
                                    "is 57 days after the deadline.")
    assert texts["next_step"] == ("Next step: ask the grid operator to confirm the date before "
                                  "the next report.")
    assert texts["decision_note"] == ("Approve confirms that no date is confirmed yet. It does "
                                      "not accept 2027-07-15 as the new date.")
    one_day = provisional_facts({**PROVISIONAL, "provisional_date": "2027-05-20",
                                 "days_after_deadline": 1})
    assert one_day["facts"]["After the deadline"] == "1 day"
    assert "is 1 day after the deadline." in one_day["consequence"]
    every_text = " ".join([*(v for v in texts.values() if isinstance(v, str)),
                           *texts["facts"], *texts["facts"].values()])
    assert not re.search(r"\b(RED|AMBER|GREEN)\b", every_text)


def test_decision_log_marks_a_letter_check_and_escapes_the_name():
    from mvp.views import project_cell_html
    assert project_cell_html("Project <A>", "A:2026-12-03") == "Project &lt;A&gt;"
    cell = project_cell_html("Project <A>", "A:UPLOAD-20261203T100000000Z")
    assert cell.startswith("Project &lt;A&gt;<div") and cell.endswith(">Letter check</div>")
    rows = decision_rows([{"project_id": "A", "run_id": "A:UPLOAD-20261203T100000000Z",
                           "evidence_status": "RED", "decision": "reject", "reviewer": "R",
                           "comment": "Wrong project", "decided_at": "2026-12-03T10:00:00+00:00"}],
                         {"A": "Project A"})
    assert "Letter check" in decision_log_html(rows)


def test_a_wide_table_scrolls_in_a_box_that_takes_the_keyboard_focus():
    html = portfolio_html(portfolio_rows(states("A", [run("A")])))
    assert 'class="pmo-scroll" tabindex="0" role="region"' in html
    assert 'aria-label="Reported and evidence status of all projects"' in html
    assert f".pmo-scroll:focus-visible{{outline:2px solid {FOCUS}" in html
    for surface in (PAGE, PANEL):
        assert contrast(FOCUS, surface) >= 3


def test_a_negative_buffer_says_after_the_deadline():
    from mvp.views import late_html
    assert late_html(None) == late_html(0) == late_html(5) == ""
    assert "(after the deadline)" in late_html(-20) and SECONDARY in late_html(-20)
    project = {"reported_status": "GREEN"}
    assert "(after the deadline)" in gap_block_html(project, "RED", False, -20)
    assert "after the deadline" not in gap_block_html(project, "GREEN", False, 30)
    assert ">Unknown<" in gap_block_html(project, "NO_EVIDENCE", False, None)
