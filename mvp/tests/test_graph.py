"""Tests for the review workflow and the decision log, using the offline backend.

Only synthetic dev projects are used: SYN2-01 (GREEN), SYN2-02 (RED), SYN2-04 (AMBER) and
SYN2-06 (NO_EVIDENCE). The held-out test set is not used.
"""
import csv
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from langgraph.types import Command

from mvp.config import ROOT, Settings
from mvp.graph import (NO_MODEL, PROJECT_FIELDS, ReviewError, ReviewWorkflow, WorkflowError,
                       review_problem)
from mvp.llm import EvidenceExtractor, Extraction, no_evidence
from mvp.store import (COLUMNS, DecisionExists, DecisionStore, csv_value, report_section,
                       to_csv)

GREEN, RED, AMBER, NO_EVIDENCE = "SYN2-01", "SYN2-02", "SYN2-04", "SYN2-06"
DAY = date(2026, 12, 1)
REVIEWER = "Invented Reviewer"
REQUIRED_COLUMNS = [
    "run_id", "project_id", "run_at", "evidence_status", "expected_date", "buffer_days",
    "source_id", "quote", "quote_en", "rationale", "model", "ai_generated", "decision",
    "comment", "reviewer", "review_opened_at", "decided_at"]


class Clock:
    def __init__(self):
        self.moment = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)

    def __call__(self):
        return self.moment

    def forward(self, **duration):
        self.moment += timedelta(**duration)


class CountingExtractor:
    """Counts calls to an extractor and keeps the documents it received."""

    def __init__(self, extractor):
        self.extractor, self.calls, self.documents = extractor, 0, None

    def extract(self, project, documents):
        self.calls, self.documents = self.calls + 1, documents
        return self.extractor.extract(project, documents)


@pytest.fixture
def config(tmp_path):
    return replace(Settings(), llm_backend="offline", runtime_dir=tmp_path / "runtime")


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def workflow(config, clock):
    with ReviewWorkflow(config, now=clock) as result:
        yield result


def decide(workflow, project_id, decision="approve", comment="Checked with the source"):
    run = workflow.start(project_id)
    workflow.open_review(run.run_id)
    return workflow.submit_review(run.run_id, decision, comment, REVIEWER)


def read_export(config):
    with config.export_file.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def files_contain(folder, value):
    files = [path for path in folder.rglob("*") if path.is_file()]
    assert files
    return any(value.encode() in path.read_bytes() for path in files)


# --- The workflow stops for a review ---

def test_steps_run_in_the_required_order(workflow):
    run = workflow.start(GREEN)
    edges = {(e.source, e.target) for e in workflow.graph.get_graph().edges}
    steps = ["__start__", "load_project", "redact_pii", "retrieve", "extract",
             "check_and_score", "human_review", "record_decision", "__end__"]
    assert edges == set(zip(steps, steps[1:]))
    assert run.next_step == "human_review"


def test_draft_waits_for_a_review_and_nothing_is_recorded(workflow, config):
    run = workflow.start(RED, DAY)
    assert (run.run_id, run.is_open) == ("SYN2-02:2026-12-01", True)
    assert run.request["draft_status"]["evidence_status"] == "RED"
    assert run.request["ai_generated"] is True
    assert run.request["model"] == NO_MODEL["offline"]
    assert workflow.store.get(run.run_id) is None
    assert not config.export_file.exists()


def test_state_has_the_required_fields_and_no_reference_answers(workflow):
    values = workflow.start(GREEN).values
    assert {"project", "documents", "llm_documents", "evidence", "status",
            "retrieval_trace", "pii_summary", "errors"} <= set(values)
    assert "review" not in values  # added by the reviewer
    assert "raw_documents" not in values
    assert not {"reference", "split"} & set(values["project"])
    assert "decisive_source_id" not in json.dumps(values)


# --- Review paths ---

def test_approve_path(workflow, config):
    run = workflow.start(GREEN)
    workflow.open_review(run.run_id)
    run = workflow.submit_review(run.run_id, "approve", "", f"  {REVIEWER} ")
    assert (run.is_open, run.next_step) == (False, None)
    assert set(run.values["review"]) == {"decision", "comment", "reviewer", "timestamp"}
    record = workflow.store.get(run.run_id)
    assert (record["decision"], record["comment"], record["reviewer"]) == (
        "approve", "", REVIEWER)
    assert (record["evidence_status"], record["expected_date"]) == ("GREEN", "2026-12-20")
    assert read_export(config)[0]["report_section"] == "On track"


def test_approve_red_with_a_comment(workflow, config):
    run = decide(workflow, RED, comment="Escalated to the grid operator")
    record = workflow.store.get(run.run_id)
    assert (record["evidence_status"], record["buffer_days"]) == ("RED", -20)
    assert record["comment"] == "Escalated to the grid operator"
    assert read_export(config)[0]["report_section"] == "At risk"


def test_reject_with_a_comment(workflow, config):
    run = decide(workflow, RED, "reject", "A new date was given by phone")
    record = workflow.store.get(run.run_id)
    assert (record["decision"], record["comment"]) == (
        "reject", "A new date was given by phone")
    # Rejected drafts stay in the log, but have no section in the CEO report.
    assert read_export(config)[0]["report_section"] == ""


@pytest.mark.parametrize("project_id, decision, comment, message", [
    (GREEN, "reject", "", "comment to reject this status"),
    (RED, "reject", "  \n", "comment to reject this status"),
    (RED, "approve", "", "comment to approve a RED status"),
    (RED, "approve", " \t ", "comment to approve a RED status"),
    (RED, "approve", None, "comment to approve a RED status"),
])
def test_missing_comment_is_refused(workflow, project_id, decision, comment, message):
    run = workflow.start(project_id)
    with pytest.raises(ReviewError, match=message):
        workflow.submit_review(run.run_id, decision, comment, REVIEWER)
    assert workflow.get(run.run_id).is_open
    assert workflow.store.get(run.run_id) is None
    # A valid review still works afterwards.
    workflow.submit_review(run.run_id, decision, "Checked", REVIEWER)
    assert workflow.store.get(run.run_id)["comment"] == "Checked"


@pytest.mark.parametrize("answer, message", [
    (None, "'approve' or 'reject'"),
    ("approve", "'approve' or 'reject'"),
    ({"decision": "Approve", "reviewer": "R"}, "'approve' or 'reject'"),
    ({"decision": "approve"}, "Enter your name"),
    ({"decision": "approve", "reviewer": "  "}, "Enter your name"),
    ({"decision": "approve", "reviewer": 7}, "Enter your name"),
])
def test_other_invalid_reviews_are_refused(answer, message):
    assert message in review_problem(answer, "GREEN")


@pytest.mark.parametrize("decision, status", [("reject", "GREEN"), ("approve", "RED"),
                                              ("reject", "RED")])
def test_a_missing_name_and_comment_are_named_in_one_message(decision, status):
    answer = {"decision": decision, "comment": " ", "reviewer": ""}
    assert review_problem(answer, status) == ("Add a comment and your name to record the "
                                              "decision")
    # Without a required comment, only the name is missing.
    assert review_problem({"decision": "approve", "reviewer": ""}, "GREEN") == (
        "Enter your name to record the decision")


@pytest.mark.parametrize("project_id, status", [(AMBER, "AMBER"), (NO_EVIDENCE, "NO_EVIDENCE")])
def test_other_statuses_can_be_approved_without_a_comment(workflow, project_id, status):
    run = decide(workflow, project_id, comment="")
    assert workflow.store.get(run.run_id)["evidence_status"] == status


def test_the_graph_checks_reviews_even_without_the_wrapper(workflow):
    run = workflow.start(RED)
    thread = {"configurable": {"thread_id": run.run_id}}
    for answer, message in (
            ({"decision": "approve", "comment": "", "reviewer": REVIEWER}, "approve a RED"),
            ({"decision": "reject", "comment": " ", "reviewer": REVIEWER}, "to reject")):
        workflow.graph.invoke(Command(resume=answer), thread)
        open_run = workflow.get(run.run_id)
        assert message in open_run.request["problem"]
        assert workflow.store.get(run.run_id) is None
    workflow.open_review(run.run_id)
    workflow.graph.invoke(Command(resume={
        "decision": "reject", "comment": "Wrong source", "reviewer": REVIEWER}), thread)
    # The refused approval is replayed, but it must not be accepted now.
    assert workflow.store.get(run.run_id)["decision"] == "reject"


def test_a_finished_or_unknown_review_cannot_be_submitted(workflow):
    run = decide(workflow, GREEN)
    for run_id in (run.run_id, "SYN2-01:1999-01-01"):
        with pytest.raises(ReviewError, match="no open review"):
            workflow.submit_review(run_id, "reject", "Too late", REVIEWER)
        with pytest.raises(ReviewError, match="no open review"):
            workflow.open_review(run_id)
    assert workflow.store.get(run.run_id)["decision"] == "approve"


# --- Restarts and repeated runs ---

def run_process(config, code):
    environment = {**os.environ, "PMO_LLM_BACKEND": "offline",
                   "PMO_RUNTIME_DIR": str(config.runtime_dir), "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, env=environment, capture_output=True,
        # A fresh process loads Presidio, spaCy and the retrieval models, which takes about
        # a minute on a busy machine.
        text=True, encoding="utf-8", timeout=180)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


def test_review_resumes_in_a_fresh_process(config):
    setup = ("import json, os\nfrom datetime import date\nfrom mvp.config import settings\n"
             "from mvp.graph import ReviewWorkflow\nw = ReviewWorkflow(settings())\n")
    first = run_process(config, setup + (
        "r = w.start('SYN2-02', date(2026, 12, 1)); w.open_review(r.run_id)\n"
        "print(json.dumps([os.getpid(), r.run_id, r.is_open,\n"
        "                  w.store.review_opened_at(r.run_id)]))"))
    second = run_process(config, setup + (
        "ids = w.open_run_ids(); r = w.get(ids[0])\n"
        "status = r.request['draft_status']['evidence_status']\n"
        "w.submit_review(ids[0], 'approve', 'Checked', 'Invented Reviewer')\n"
        "print(json.dumps([os.getpid(), ids, status, w.open_run_ids(),\n"
        "                  w.store.get(ids[0])]))"))
    assert first[0] != second[0]
    assert first[1:3] == ["SYN2-02:2026-12-01", True]
    assert second[1:4] == [["SYN2-02:2026-12-01"], "RED", []]
    record = second[4]
    assert (record["decision"], record["ai_generated"]) == ("approve", 1)
    assert record["review_opened_at"] == first[3]


def test_starting_again_does_not_call_the_llm_twice(config, clock):
    extractor = CountingExtractor(EvidenceExtractor(config))
    with ReviewWorkflow(config, extractor, clock) as workflow:
        run = workflow.start(GREEN)
        assert workflow.start(GREEN) == run
        workflow.submit_review(run.run_id, "approve", "", REVIEWER)
        assert workflow.start(GREEN).next_step is None
        assert extractor.calls == 1
        clock.forward(days=1)
        assert workflow.start(GREEN).run_id == "SYN2-01:2026-12-02"
        assert extractor.calls == 2


def test_open_reviews_from_earlier_days_are_listed(workflow, clock):
    workflow.start(GREEN)
    clock.forward(days=1)
    workflow.start(RED)
    decide(workflow, AMBER)
    assert workflow.open_run_ids() == ["SYN2-01:2026-12-01", "SYN2-02:2026-12-02"]


def test_recorded_decision_is_not_replaced_if_the_checkpoints_are_lost(config, clock):
    with ReviewWorkflow(config, now=clock) as workflow:
        run = decide(workflow, GREEN)
    for path in config.runtime_dir.glob("checkpoints.sqlite*"):
        path.unlink()
    with ReviewWorkflow(config, now=clock) as workflow:
        with pytest.raises(ReviewError, match="already recorded"):
            workflow.start(GREEN)
        assert workflow.store.get(run.run_id)["decision"] == "approve"


@pytest.mark.parametrize("saved_before_crash", [False, True])
def test_crash_while_recording_is_repaired(workflow, clock, monkeypatch, saved_before_crash):
    run = workflow.start(GREEN)
    record = workflow.store.record

    def crash(decision):
        if saved_before_crash:
            record(decision)
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(workflow.store, "record", crash)
    with pytest.raises(sqlite3.OperationalError):
        workflow.submit_review(run.run_id, "approve", "", REVIEWER)
    assert workflow.get(run.run_id).next_step == "record_decision"
    decided_at = clock().isoformat(timespec="milliseconds")
    clock.forward(minutes=5)
    monkeypatch.setattr(workflow.store, "record", record)
    assert workflow.start(GREEN).next_step is None
    assert workflow.store.get(run.run_id)["decided_at"] == decided_at


# --- Decision log ---

def test_every_record_is_marked_as_ai_generated(workflow, config):
    for project_id, decision in ((GREEN, "approve"), (RED, "reject"), (AMBER, "approve"),
                                 (NO_EVIDENCE, "approve")):
        decide(workflow, project_id, decision)
    with closing(sqlite3.connect(config.db_file)) as db:
        rows = db.execute("SELECT run_id, model, ai_generated FROM decisions").fetchall()
    assert len(rows) == 4
    assert all(run_id and model and marked == 1 for run_id, model, marked in rows)
    exported = read_export(config)
    assert len(exported) == 4
    assert all(r["run_id"] and r["model"] and r["ai_generated"] == "true" for r in exported)


@pytest.mark.parametrize("backend, model, expected", [
    ("live", "openai:gpt-4o-mini", "openai:gpt-4o-mini"),
    ("unavailable", None, "none (LLM unavailable)"),
])
def test_marking_for_live_and_unavailable_drafts(config, clock, backend, model, expected):
    result = Extraction(no_evidence("LLM unavailable"), backend, model)
    extractor = SimpleNamespace(extract=lambda project, documents: result)
    with ReviewWorkflow(config, extractor, clock) as workflow:
        run = decide(workflow, RED, comment="")
        record = workflow.store.get(run.run_id)
        assert (record["model"], record["ai_generated"]) == (expected, 1)
        assert record["evidence_status"] == "NO_EVIDENCE"
        assert run.values["errors"] == (
            ["LLM unavailable"] if backend == "unavailable" else [])


def test_review_time_starts_when_the_review_is_first_opened(workflow, clock):
    run = workflow.start(GREEN)
    clock.forward(hours=48)  # waiting time is not review time
    workflow.open_review(run.run_id)
    clock.forward(minutes=3)
    workflow.open_review(run.run_id)  # opened again
    clock.forward(minutes=4)
    workflow.submit_review(run.run_id, "approve", "", REVIEWER)
    record = workflow.store.get(run.run_id)
    opened, decided = (datetime.fromisoformat(record[name])
                       for name in ("review_opened_at", "decided_at"))
    assert decided - opened == timedelta(minutes=7)
    assert opened - datetime.fromisoformat(record["run_at"]) == timedelta(hours=48)


def test_review_that_was_never_opened_has_a_review_time_of_zero(workflow, clock):
    run = workflow.start(GREEN)
    clock.forward(hours=2)
    workflow.submit_review(run.run_id, "approve", "", REVIEWER)
    record = workflow.store.get(run.run_id)
    assert record["review_opened_at"] == record["decided_at"]


def test_export_has_the_required_columns_and_sections(workflow, config):
    for project_id in (GREEN, RED, AMBER, NO_EVIDENCE):
        decide(workflow, project_id)
    rows = read_export(config)
    assert list(COLUMNS) == REQUIRED_COLUMNS
    people = ["comment", "reviewer", "review_opened_at"]
    assert list(rows[0]) == [*(c for c in REQUIRED_COLUMNS if c not in people),
                             "report_section"]
    assert {r["project_id"]: r["report_section"] for r in rows} == {
        GREEN: "On track", RED: "At risk", AMBER: "At risk", NO_EVIDENCE: "No evidence"}
    assert {r["buffer_days"] for r in rows if r["project_id"] == RED} == {"-20"}
    assert report_section("RED", "reject") == ""


def test_export_leaves_out_reviewer_data_but_database_and_page_download_keep_it(
        workflow, config):
    decide(workflow, RED, "reject", "A new date was given by phone")
    exported = config.export_file.read_text(encoding="utf-8-sig")
    for private in (REVIEWER, "A new date was given by phone", "reviewer", "comment",
                    "review_opened_at"):
        assert private not in exported
    record = workflow.store.all()[0]
    assert (record["reviewer"], record["comment"]) == (REVIEWER, "A new date was given by phone")
    assert record["review_opened_at"]
    page_download = list(csv.DictReader(io.StringIO(to_csv(workflow.store.all()))))
    assert list(page_download[0]) == [*REQUIRED_COLUMNS, "report_section"]
    assert page_download[0]["reviewer"] == REVIEWER


def test_export_leaves_out_upload_runs_but_the_database_keeps_them(tmp_path, record):
    store = DecisionStore(tmp_path / "log.sqlite")
    upload = {**record, "run_id": "P:UPLOAD-20261202T103015250Z",
              "source_id": "UPLOAD-20261202T103015250Z"}
    store.record(record)
    store.record(upload)
    store.export_csv(tmp_path / "export.csv")
    with (tmp_path / "export.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    assert [r["run_id"] for r in rows] == [record["run_id"]]
    assert [r["run_id"] for r in store.all()] == [record["run_id"], upload["run_id"]]


def test_failed_export_does_not_lose_the_decision(workflow, config, monkeypatch):
    def locked(path):
        raise PermissionError("file is open")
    monkeypatch.setattr(workflow.store, "export_csv", locked)
    run = decide(workflow, GREEN)
    assert run.values["errors"] == ["CSV export failed"]
    assert workflow.store.get(run.run_id)["decision"] == "approve"
    monkeypatch.undo()
    workflow.store.export_csv(config.export_file)
    assert len(read_export(config)) == 1


@pytest.mark.parametrize("value, expected", [
    ("=1+1", "'=1+1"), ("  +49", "'  +49"), ("-x", "'-x"), ("@x", "'@x"), ("\tx", "'\tx"),
    ("Größe = 5", "Größe = 5"), ("", ""), ("  ", "  "), (None, ""), (-20, -20),
])
def test_export_does_not_contain_spreadsheet_formulas(value, expected):
    assert csv_value(value) == expected


@pytest.fixture
def record():
    values = dict.fromkeys(COLUMNS)
    values.update(run_id="P:2026-12-01", project_id="P", run_at="2026-12-01T09:00",
                  evidence_status="GREEN", model="m", ai_generated=True, decision="approve",
                  comment="", reviewer=REVIEWER, review_opened_at="2026-12-01T09:00",
                  decided_at="2026-12-01T09:05")
    return values


def test_saving_the_same_record_twice_is_safe_but_changes_are_refused(tmp_path, record):
    store = DecisionStore(tmp_path / "log.sqlite")
    store.record(record)
    store.record(record)
    with pytest.raises(DecisionExists):
        store.record({**record, "decision": "reject", "comment": "Changed"})
    assert store.get(record["run_id"])["decision"] == "approve"


@pytest.mark.parametrize("changes", [
    {"decision": "reject"}, {"evidence_status": "RED"}, {"evidence_status": "BLUE"},
    {"decision": "maybe"}, {"reviewer": " "}, {"model": ""}, {"run_id": " "},
    {"model": None}, {"review_opened_at": "2026-12-01T09:06"},
])
def test_database_refuses_invalid_records(tmp_path, record, changes):
    store = DecisionStore(tmp_path / "log.sqlite")
    with pytest.raises(sqlite3.IntegrityError):
        store.record({**record, **changes})
    assert store.get("P:2026-12-01") is None


def test_draft_fields_are_always_marked_even_if_the_caller_says_otherwise(tmp_path, record):
    store = DecisionStore(tmp_path / "log.sqlite")
    store.record({**record, "ai_generated": False})
    assert store.get(record["run_id"])["ai_generated"] == 1


def test_people_are_not_scored(workflow, config):
    decide(workflow, GREEN)
    with closing(sqlite3.connect(config.db_file)) as db:
        objects = db.execute("SELECT type, name FROM sqlite_master "
                             "WHERE name NOT LIKE 'sqlite_%'").fetchall()
        opening_columns = [r[1] for r in db.execute("PRAGMA table_info(review_openings)")]
    assert set(objects) == {("table", "decisions"), ("table", "review_openings")}
    assert opening_columns == ["run_id", "opened_at"]
    for path in (ROOT / "mvp").glob("*.py"):
        assert not re.search(r"group\s*by|groupby", path.read_text(encoding="utf-8"), re.I), path


# --- Personal data and synthetic data ---

def project_file(tmp_path, **changes):
    cases = json.loads((ROOT / "data/project_documents_v2_synthetic.json")
                       .read_text(encoding="utf-8"))
    case = {**next(c for c in cases if c["project_id"] == GREEN), **changes}
    case["documents"][0]["text"] += " RAW-MARKER-4711"
    case["documents"][0]["author"] = "AUTHOR-MARKER-0815"
    path = tmp_path / "projects_synthetic.json"
    path.write_text(json.dumps([case]), encoding="utf-8")
    return path


def test_only_synthetic_data_is_accepted_and_nothing_is_saved(config, tmp_path):
    config = replace(config, data_file=project_file(tmp_path, data_label="real"))
    extractor = CountingExtractor(EvidenceExtractor(config))
    with ReviewWorkflow(config, extractor) as workflow:
        with pytest.raises(ValueError, match="Only synthetic data"):
            workflow.start(GREEN, DAY)
        assert extractor.calls == 0
        assert workflow.get("SYN2-01:2026-12-01") is None
        assert not files_contain(config.runtime_dir, "RAW-MARKER-4711")


def personal_values(project_id):
    """The invented names, e-mail addresses and phone numbers of one project."""
    cases = json.loads((ROOT / "data/project_documents_v2_synthetic.json")
                       .read_text(encoding="utf-8"))
    case = next(c for c in cases if c["project_id"] == project_id)
    values = {d["author"] for d in case["documents"]}
    for d in case["documents"]:
        values.update(d["text"].rsplit("\n", 1)[-1].split(" | "))  # e-mail | phone
    return values


def test_llm_and_saved_files_never_see_personal_data(config):
    extractor = CountingExtractor(EvidenceExtractor(config))
    values = personal_values(GREEN)
    with ReviewWorkflow(config, extractor) as workflow:
        run = workflow.start(GREEN, DAY)
        sent = json.dumps(extractor.documents, ensure_ascii=False)
        assert "<PERSON_1>" in sent and "<EMAIL_ADDRESS_1>" in sent
        assert run.values["pii_summary"]["applied"] is True
        assert run.values["pii_summary"]["counts"]["PERSON"] >= 2
        # The rules found the quote in the redacted text.
        assert run.request["draft_status"]["evidence_status"] == "GREEN"
        workflow.submit_review(run.run_id, "approve", "", REVIEWER)
        for value in values:
            assert value not in sent
            assert not files_contain(config.runtime_dir, value), value


def test_original_documents_are_never_saved(config, tmp_path):
    config = replace(config, data_file=project_file(tmp_path))
    extractor = CountingExtractor(EvidenceExtractor(config))
    with ReviewWorkflow(config, extractor) as workflow:
        run = workflow.start(GREEN, DAY)
        # The marker is not personal data, so it reaches the LLM in the redacted text.
        assert "RAW-MARKER-4711" in json.dumps(extractor.documents)
        # The author field exists only in the original documents.
        assert "author" not in extractor.documents[0]
        assert not files_contain(config.runtime_dir, "AUTHOR-MARKER-0815")
        workflow.submit_review(run.run_id, "approve", "", REVIEWER)
        assert not files_contain(config.runtime_dir, "AUTHOR-MARKER-0815")


def test_rules_get_all_documents_even_if_the_llm_gets_fewer(config, tmp_path, monkeypatch):
    """If retrieval misses the newest e-mail, an older e-mail must not set a colour."""
    import mvp.graph as graph_module
    add_node = graph_module.StateGraph.add_node

    def retrieve(state):
        chosen = [d for d in state["documents"] if d["source_id"] == "SYN2-05-MAIL-2"]
        return {"llm_documents": chosen, "retrieval_trace": {"applied": True}}

    def add_test_node(self, name, step):
        return add_node(self, name, retrieve if name == "retrieve" else step)
    monkeypatch.setattr(graph_module.StateGraph, "add_node", add_test_node)
    with ReviewWorkflow(config) as workflow:
        status = workflow.start("SYN2-05", DAY).request["draft_status"]
    assert status["evidence_status"] == "NO_EVIDENCE"
    assert "SYN2-05-MAIL-3" in status["check_message"]


def test_unknown_project_is_refused_and_not_saved(workflow):
    with pytest.raises(ValueError, match="Unknown project"):
        workflow.start("SYN2-99", DAY)
    assert workflow.get("SYN2-99:2026-12-01") is None
    assert workflow.open_run_ids() == []


# --- Choosing the dev or test projects ---

@pytest.mark.parametrize("split, count", [("", 30), ("dev", 10), ("test", 20)])
def test_project_split_chooses_projects(config, split, count):
    from mvp.graph import load_cases
    cases = load_cases(replace(config, project_split=split))
    assert len(cases) == count
    data = json.loads(config.data_file.read_text(encoding="utf-8"))
    splits = {c["project_id"]: c["split"] for c in data}
    assert {splits[project_id] for project_id in cases} == ({"dev", "test"} if not split
                                                           else {split})
    for case in cases.values():
        assert set(case["project"]) == set(PROJECT_FIELDS)
        assert not {"split", "reference"} & set(case["project"])


@pytest.mark.parametrize("value, expected", [
    (None, ""), ("", ""), ("dev", "dev"), (" Test ", "test")])
def test_project_split_is_read_from_the_environment(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("PMO_PROJECT_SPLIT", raising=False)
    else:
        monkeypatch.setenv("PMO_PROJECT_SPLIT", value)
    assert Settings().project_split == expected


def test_invalid_project_split_is_refused(monkeypatch):
    monkeypatch.setenv("PMO_PROJECT_SPLIT", "all")
    with pytest.raises(ValueError, match="PMO_PROJECT_SPLIT must be dev, test or empty"):
        Settings()


def test_project_outside_the_split_cannot_be_started(config, clock):
    test_project = "SYN2-11"
    data = json.loads(config.data_file.read_text(encoding="utf-8"))
    assert next(c for c in data if c["project_id"] == test_project)["split"] == "test"
    extractor = CountingExtractor(EvidenceExtractor(config))
    with ReviewWorkflow(replace(config, project_split="dev"), extractor, clock) as workflow:
        with pytest.raises(WorkflowError, match="Unknown project in the dev split: SYN2-11"):
            workflow.start(test_project)
        assert extractor.calls == 0
        assert workflow.start(GREEN).values["project"]["project_id"] == GREEN


def test_split_and_reference_answers_stay_out_of_the_workflow(config):
    with ReviewWorkflow(replace(config, project_split="dev")) as workflow:
        values = workflow.start(GREEN, DAY).values
    text = json.dumps(values)
    for private in ('"split"', '"dev"', "decisive_source_id", "true_status", "scenario"):
        assert private not in text


def test_runtime_files_are_in_the_ignored_folder(monkeypatch):
    monkeypatch.delenv("PMO_RUNTIME_DIR", raising=False)
    settings = Settings()
    folder = ROOT / "mvp/runtime"
    assert settings.db_file == folder / "pmo.sqlite"
    assert settings.checkpoint_file == folder / "checkpoints.sqlite"
    assert settings.export_file == folder / "decisions_export.csv"
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "mvp/runtime/" in ignored


# --- Replacing drafts ---

class ScriptedExtractor:
    """Returns one result for each backend in the list, in order."""

    def __init__(self, *backends):
        self.backends = list(backends)

    def extract(self, project, documents):
        return Extraction(no_evidence("Test"), self.backends.pop(0), "openai:gpt-4o-mini")


@pytest.mark.parametrize("mode, first, replaced", [
    ("live", "unavailable", True),
    ("offline", "unavailable", True),
    ("live", "offline", True),
    ("live", "live", False),
    ("offline", "offline", False),
    ("offline", "live", False),  # switching to offline mode must not remove AI drafts
])
def test_only_unusable_drafts_are_replaced(config, clock, mode, first, replaced):
    config = replace(config, llm_backend=mode)
    with ReviewWorkflow(config, ScriptedExtractor(first, "live"), clock) as workflow:
        old = workflow.start(GREEN)
        clock.forward(minutes=1)
        new = workflow.start(GREEN)
        assert new.run_id == old.run_id
        assert (new.values["run"]["run_at"] != old.values["run"]["run_at"]) is replaced
        assert new.values["run"]["backend"] == ("live" if replaced else first)


def test_replaced_draft_needs_a_new_review(config, clock):
    with ReviewWorkflow(config, ScriptedExtractor("unavailable", "live"), clock) as workflow:
        old = workflow.start(GREEN)
        workflow.open_review(old.run_id)
        clock.forward(minutes=10)
        new = workflow.start(GREEN)
        assert workflow.store.review_opened_at(new.run_id) is None
        old_run_at, new_run_at = (r.values["run"]["run_at"] for r in (old, new))
        with pytest.raises(ReviewError, match="has been replaced"):
            workflow.submit_review(new.run_id, "approve", "", REVIEWER, old_run_at)
        assert workflow.store.get(new.run_id) is None
        workflow.submit_review(new.run_id, "approve", "", REVIEWER, new_run_at)
        assert workflow.store.get(new.run_id)["decision"] == "approve"


def test_decided_run_is_not_replaced(config, clock):
    with ReviewWorkflow(config, ScriptedExtractor("unavailable"), clock) as workflow:
        decide(workflow, GREEN)
        assert workflow.start(GREEN).next_step is None  # the LLM is not called again


def test_unsaved_decision_from_an_earlier_day_is_recorded(workflow, clock, monkeypatch):
    run = workflow.start(GREEN)
    record = workflow.store.record

    def locked(decision):
        raise sqlite3.OperationalError("database is locked")
    monkeypatch.setattr(workflow.store, "record", locked)
    with pytest.raises(sqlite3.OperationalError):
        workflow.submit_review(run.run_id, "approve", "", REVIEWER)
    monkeypatch.setattr(workflow.store, "record", record)
    clock.forward(days=1)
    workflow.finish_recording()
    assert workflow.store.get(run.run_id)["decision"] == "approve"
    assert workflow.get(run.run_id).next_step is None


# --- Provisional date after the deadline: the basis stays in the draft only ---

def test_provisional_basis_is_in_the_draft_but_not_in_the_decision_log(config, clock):
    from mvp.letters import make_letter
    text = (ROOT / "mvp/samples/letter_aster_provisional_synthetic_de.txt").read_text(
        encoding="utf-8")  # added in step 4
    letter = make_letter(text, date(2026, 12, 1), "de", "Example Grid North", clock())
    with ReviewWorkflow(config, now=clock) as workflow:
        run = workflow.check_letter(GREEN, letter)  # Project Aster, deadline 2027-05-19
        status = run.values["status"]
        assert status["evidence_status"] == "NO_EVIDENCE"
        assert status["provisional"]["provisional_date"] == "2027-07-15"
        assert status["provisional"]["days_after_deadline"] == 57
        workflow.open_review(run.run_id)
        workflow.submit_review(run.run_id, "approve", "", REVIEWER, run.values["run"]["run_at"])
        record = workflow.store.get(run.run_id)
    assert set(record) == set(COLUMNS)  # the same columns as before, no provisional field
    assert record["source_id"] is None and record["quote"] is None
    # The reason text in rationale says "provisional"; the basis itself must not be logged.
    saved = json.dumps(record, ensure_ascii=False)
    for basis_only in ("qualifier", "provisional_date", "days_after_deadline",
                       "Dieser Termin ist vorläufig und steht unter dem Vorbehalt der Netzfreigabe."):
        assert basis_only not in saved
