"""Tests for mvp/mcp_server.py. They call the MCP server in-process; no network, no LLM."""
import asyncio
import hashlib
import json
import sqlite3
from dataclasses import replace

import pytest

from mcp.server.mcpserver.exceptions import ToolError

from mvp.config import Settings
from mvp.mcp_server import DATA_LABEL, NO_STATUS, create_server
from mvp.store import DecisionStore, PERSON_COLUMNS

ASTER, OTHER, REJECTED_LATER, PENDING_LATER = "SYN2-01", "SYN2-02", "SYN2-03", "SYN2-04"
REVIEWER = "Reviewer Synthetic-One"
PERSON_TEXT = "comment text that must not leak"


def decision(project_id, day, status="GREEN", decision="approve", upload=False, **values):
    run_id = f"{project_id}:UPLOAD-{day}T100000000Z" if upload else f"{project_id}:{day}"
    return {"run_id": run_id, "project_id": project_id, "run_at": f"{day}T09:00:00Z",
            "evidence_status": status, "expected_date": "2027-01-15", "buffer_days": 120,
            "source_id": f"{project_id}-MAIL-01", "quote": "Netzanschluss bis <DATE_1>",
            "quote_en": "Grid connection by <DATE_1>",
            "rationale": "<PERSON_1> confirmed the date.", "model": "openai:gpt-6-luna",
            "ai_generated": True, "decision": decision, "comment": PERSON_TEXT,
            "reviewer": REVIEWER, "review_opened_at": f"{day}T10:00:00Z",
            "decided_at": f"{day}T10:05:00Z", **values}


@pytest.fixture
def config(tmp_path):
    return replace(Settings(), llm_backend="offline", runtime_dir=tmp_path, project_split="")


@pytest.fixture
def log(config):
    store = DecisionStore(config.db_file)
    for row in (decision(ASTER, "2026-12-01", "AMBER", buffer_days=60),
                decision(ASTER, "2026-12-02", "RED", decision="reject"),
                decision(ASTER, "2026-12-03", "RED", upload=True),
                decision(ASTER, "2026-12-03", "GREEN", model="openai:gpt-5.4-mini"),
                decision(OTHER, "2026-12-02", "RED", decision="reject")):
        store.record(row)
    return config


def checkpoints(config, run_ids):
    """A checkpoint database with these runs. Only thread_id matters to the server; the
    table has the columns of LangGraph's SqliteSaver."""
    with sqlite3.connect(config.checkpoint_file) as db:
        db.execute("CREATE TABLE checkpoints (thread_id TEXT NOT NULL, checkpoint_ns TEXT NOT "
                   "NULL DEFAULT '', checkpoint_id TEXT NOT NULL, parent_checkpoint_id TEXT, "
                   "type TEXT, checkpoint BLOB, metadata BLOB, "
                   "PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id))")
        db.executemany("INSERT INTO checkpoints (thread_id, checkpoint_id) VALUES (?, '1')",
                       [(run_id,) for run_id in run_ids])
    db.close()


def call(server, name, arguments=None):
    return asyncio.run(server.call_tool(name, arguments or {}))


def payload(result):
    """The JSON text the MCP client receives."""
    assert not result.is_error, result
    return json.loads(result.content[0].text)


def test_server_exposes_exactly_the_two_read_only_tools(config):
    tools = asyncio.run(create_server(config).list_tools())
    assert sorted(tool.name for tool in tools) == ["get_portfolio_status",
                                                   "get_project_evidence"]
    for tool in tools:
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.destructive_hint is False


def test_portfolio_shows_the_latest_approved_status_only(log):
    body = payload(call(create_server(log), "get_portfolio_status"))
    projects = {item["project_id"]: item for item in body["projects"]}
    aster = projects[ASTER]["approved_status"]
    # The upload run and the rejected draft are left out; the newest approval wins.
    assert (aster["run_id"], aster["evidence_status"]) == (f"{ASTER}:2026-12-03", "GREEN")
    assert aster["report_section"] == "On track" and aster["ai_generated"] is True
    assert projects[ASTER]["reported_status"] == "GREEN"
    assert projects[OTHER]["approved_status"] is None
    assert OTHER in body["without_approved_status"] and ASTER not in body[
        "without_approved_status"]
    assert "quote" not in aster


def test_evidence_lists_approved_statuses_newest_first_with_placeholders(log):
    body = payload(call(create_server(log), "get_project_evidence", {"project_id": ASTER}))
    statuses = body["approved_statuses"]
    assert [s["run_id"] for s in statuses] == [f"{ASTER}:2026-12-03", f"{ASTER}:2026-12-01"]
    assert statuses[0]["quote"] == "Netzanschluss bis <DATE_1>"
    assert statuses[0]["rationale"] == "<PERSON_1> confirmed the date."
    assert body["model"] == "openai:gpt-5.4-mini, openai:gpt-6-luna"
    assert body["project"]["project_name"] == "Project Aster"


@pytest.mark.parametrize("name, arguments", [("get_portfolio_status", {}),
                                             ("get_project_evidence", {"project_id": ASTER})])
def test_no_reviewer_comment_or_review_time_and_always_labelled(log, name, arguments):
    body = payload(call(create_server(log), name, arguments))
    text = json.dumps(body)
    for column in PERSON_COLUMNS:
        assert f'"{column}"' not in text
    assert REVIEWER not in text and PERSON_TEXT not in text
    assert body["data_label"] == DATA_LABEL == "synthetic"
    assert body["ai_generated"] is True and body["model"]


def test_unknown_project_is_an_error(log):
    with pytest.raises(ToolError, match="Unknown project: NOPE") as error:
        call(create_server(log), "get_project_evidence", {"project_id": "NOPE"})
    # A ToolError, not a crash: the client sees the message, not "Error executing tool".
    assert type(error.value) is ToolError


def test_missing_log_is_not_created_and_gives_empty_answers(config):
    server = create_server(config)
    body = payload(call(server, "get_portfolio_status"))
    assert all(item["approved_status"] is None for item in body["projects"])
    assert body["model"] == NO_STATUS and body["data_label"] == "synthetic"
    evidence = payload(call(server, "get_project_evidence", {"project_id": ASTER}))
    assert evidence["approved_statuses"] == []
    assert not config.db_file.exists() and not config.checkpoint_file.exists()


def test_calls_do_not_change_the_decision_log(log):
    before = hashlib.sha256(log.db_file.read_bytes()).hexdigest()
    server = create_server(log)
    payload(call(server, "get_portfolio_status"))
    payload(call(server, "get_project_evidence", {"project_id": ASTER}))
    assert hashlib.sha256(log.db_file.read_bytes()).hexdigest() == before


@pytest.fixture
def newer(log):
    """REJECTED_LATER: approved, then a newer run rejected. PENDING_LATER: approved, then a
    newer run pending (checkpoint without a decision). ASTER: a decided run and a pending
    upload in the checkpoints, which do not count."""
    store = DecisionStore(log.db_file)
    for row in (decision(REJECTED_LATER, "2026-12-01", "GREEN"),
                decision(REJECTED_LATER, "2026-12-02", "RED", decision="reject"),
                decision(PENDING_LATER, "2026-12-01", "AMBER")):
        store.record(row)
    checkpoints(log, [f"{ASTER}:2026-12-03", f"{ASTER}:UPLOAD-20261204T100000000Z",
                      f"{PENDING_LATER}:2026-12-01", f"{PENDING_LATER}:2026-12-04"])
    return log


def test_portfolio_flags_approved_statuses_with_a_newer_pending_or_rejected_run(newer):
    body = payload(call(create_server(newer), "get_portfolio_status"))
    projects = {item["project_id"]: item for item in body["projects"]}
    assert projects[ASTER]["superseded_by_newer_run"] is False
    assert projects[ASTER]["status_note"].startswith("Current:")
    rejected = projects[REJECTED_LATER]
    assert rejected["superseded_by_newer_run"] is True
    assert f"({REJECTED_LATER}:2026-12-02) is rejected" in rejected["status_note"]
    pending = projects[PENDING_LATER]
    assert pending["superseded_by_newer_run"] is True
    assert f"({PENDING_LATER}:2026-12-04) is pending review" in pending["status_note"]
    # The approved status is still shown, with the flag next to it.
    assert pending["approved_status"]["run_id"] == f"{PENDING_LATER}:2026-12-01"
    # A project with only a rejected run has nothing to supersede.
    assert projects[OTHER]["superseded_by_newer_run"] is False
    assert projects[OTHER]["status_note"].startswith("No approved status yet")


def test_evidence_carries_the_same_flag_and_checkpoints_stay_unchanged(newer):
    before = hashlib.sha256(newer.checkpoint_file.read_bytes()).hexdigest()
    server = create_server(newer)
    flags = {project_id: payload(call(server, "get_project_evidence",
                                      {"project_id": project_id}))
             for project_id in (ASTER, REJECTED_LATER, PENDING_LATER)}
    assert {k: v["superseded_by_newer_run"] for k, v in flags.items()} == {
        ASTER: False, REJECTED_LATER: True, PENDING_LATER: True}
    assert all(v["status_note"] for v in flags.values())
    assert hashlib.sha256(newer.checkpoint_file.read_bytes()).hexdigest() == before
