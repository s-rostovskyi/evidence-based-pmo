"""A read-only MCP server for approved project statuses. Run from the repository root:

    python -m mvp.mcp_server

It talks MCP over stdio, so an MCP client such as Claude Desktop starts it (see "MCP server"
in mvp/mvp_documentation.md). It has two tools:

- get_portfolio_status(): the latest approved status of each project.
- get_project_evidence(project_id): the approved statuses of one project with their source,
  quote and rationale.

Rules:
- Only approved statuses are returned. Rejected drafts, open drafts and runs with an
  uploaded letter (run IDs with ":UPLOAD-") are left out, as in the CSV export for Tableau.
- superseded_by_newer_run and status_note say whether the project has a newer run that is
  pending or rejected. The CEO report then hides the approved status, so it may be out of
  date. Rejected runs come from the decision log. Pending runs are not in the decision log:
  they are runs in the checkpoint database without a recorded decision, as in the review app.
- No tool can change, approve or reject a status. The server only calls the read functions
  of mvp/store.py, opens the checkpoint database read-only to list run IDs (it does not read
  the checkpoints themselves) and never calls the LLM. Missing files are not created.
- As in mvp/api.py, the output has no reviewer, comment or review times. The system assesses
  projects, not people. Quotes and rationales come from the decision log, which stores them
  with placeholders such as <PERSON_1> instead of personal data.
- An unknown project ID returns a plain message. Any other failure returns only "Error
  executing tool <name>"; the details go to the server log (stderr), not to the client.
- Every response carries data_label "synthetic" and, for EU AI Act Art. 50(2),
  ai_generated true and the model that drafted the statuses.
"""
import json
import sqlite3
from contextlib import closing

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from mvp.config import settings
from mvp.letters import is_upload
from mvp.store import DecisionStore, report_section

DATA_LABEL = "synthetic"
NOTE = ("AI-drafted and approved by a project manager. Synthetic data. Read-only: statuses "
        "are approved or rejected only in the review app.")
NO_STATUS = "none (no approved status)"
PROJECT_FIELDS = ("project_id", "project_name", "technology", "capacity_mw", "deadline",
                  "planned_commissioning_date", "reported_status")
STATUS_FIELDS = ("run_id", "run_at", "decided_at", "evidence_status", "expected_date",
                 "buffer_days", "source_id", "model")
EVIDENCE_FIELDS = ("quote", "quote_en", "rationale")
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False,
                            idempotent_hint=True, open_world_hint=False)


def load_projects(config):
    """The projects of the synthetic data file, without documents or reference answers.
    PMO_PROJECT_SPLIT applies as in the app."""
    cases = json.loads(config.data_file.read_text(encoding="utf-8"))
    return {case["project_id"]: {name: case.get(name) for name in PROJECT_FIELDS}
            for case in cases
            if not config.project_split or case["split"] == config.project_split}


def run_key(run_id):
    """Run IDs end with an ISO date, so this key sorts runs of one project by age."""
    return run_id.rsplit(":", 1)[-1]


def decisions(config):
    """Decisions without uploaded letters, oldest run first."""
    if not config.db_file.exists():
        return []
    return [row for row in DecisionStore(config.db_file).all() if not is_upload(row["run_id"])]


def checkpoint_run_ids(config):
    """The run IDs in the checkpoint database, read-only. Only the IDs are read."""
    if not config.checkpoint_file.exists():
        return set()
    uri = config.checkpoint_file.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=10)) as db:
        try:
            # thread_id is the run ID (ReviewWorkflow._thread in mvp/graph.py).
            return {row[0] for row in db.execute("SELECT DISTINCT thread_id FROM checkpoints")}
        except sqlite3.OperationalError:  # no run has been started yet
            return set()


def newer_runs(config, rows):
    """For each project, its runs that can supersede an approved status: rejected runs from
    the decision log, and pending runs (a checkpoint without a recorded decision). Uploaded
    letters do not count, as in the CEO report."""
    decided = {row["run_id"] for row in rows}
    runs = {}
    for row in rows:
        if row["decision"] == "reject":
            runs.setdefault(row["project_id"], []).append((row["run_id"], "rejected"))
    for run_id in checkpoint_run_ids(config) - decided:
        if not is_upload(run_id) and ":" in run_id:
            runs.setdefault(run_id.split(":", 1)[0], []).append((run_id, "pending review"))
    return runs


def currency(latest, newer):
    """superseded_by_newer_run and status_note for a project's latest approved status."""
    if latest is None:
        return {"superseded_by_newer_run": False,
                "status_note": "No approved status yet, so there is nothing to supersede."}
    later = sorted((run for run in newer if run_key(run[0]) > run_key(latest["run_id"])),
                   key=lambda run: run_key(run[0]))
    if not later:
        return {"superseded_by_newer_run": False,
                "status_note": "Current: no newer run is pending or rejected. The CEO report "
                               "shows this approved status."}
    run_id, state = later[-1]
    return {"superseded_by_newer_run": True,
            "status_note": f"Superseded: a newer run ({run_id}) is {state}, so the CEO report "
                           f"does not show this approved status. It may be out of date."}


def status_of(row, evidence=False):
    """The public fields of one approved decision. There is no reviewer, comment or review
    time here, by design."""
    names = STATUS_FIELDS + (EVIDENCE_FIELDS if evidence else ())
    return {**{name: row[name] for name in names}, "ai_generated": True,
            "report_section": report_section(row["evidence_status"], row["decision"])}


def envelope(models, **content):
    """The fields every response carries."""
    found = sorted({model for model in models if model})
    return {"data_label": DATA_LABEL, "ai_generated": True,
            "model": ", ".join(found) if found else NO_STATUS, "note": NOTE, **content}


def portfolio_status(config):
    projects, rows = load_projects(config), decisions(config)
    newer = newer_runs(config, rows)
    latest = {}
    for row in rows:
        if row["decision"] == "approve" and row["project_id"] in projects:
            latest[row["project_id"]] = row  # oldest run first, so the last one wins
    items = [{**project,
              **currency(latest.get(project_id), newer.get(project_id, [])),
              "approved_status": status_of(latest[project_id])
              if project_id in latest else None}
             for project_id, project in projects.items()]
    return envelope((row["model"] for row in latest.values()), projects=items,
                    without_approved_status=[i["project_id"] for i in items
                                             if i["approved_status"] is None])


def project_evidence(config, project_id):
    projects = load_projects(config)
    if project_id not in projects:
        raise ToolError(f"Unknown project: {project_id}. Call get_portfolio_status for the "
                         f"project IDs.")
    rows = decisions(config)
    newer = newer_runs(config, rows).get(project_id, [])
    approved = [row for row in rows
                if row["project_id"] == project_id and row["decision"] == "approve"]
    approved.reverse()  # newest first
    return envelope((row["model"] for row in approved), project=projects[project_id],
                    **currency(approved[0] if approved else None, newer),
                    approved_statuses=[status_of(row, evidence=True) for row in approved])


def create_server(config=None):
    """config is for tests. By default, the settings are read from the environment on each
    call, like the app."""
    current = (lambda: config) if config else settings
    server = MCPServer(
        "evidence-based-pmo",
        instructions="Read-only access to approved RAG statuses of solar and battery "
                     "storage projects (synthetic data). Every status cites its source. "
                     "The server cannot approve, reject or change a status.")

    @server.tool(annotations=READ_ONLY)
    def get_portfolio_status() -> dict:
        """The latest approved evidence status (RED, AMBER, GREEN or NO_EVIDENCE) of each
        project, next to the status the project reported. superseded_by_newer_run is true
        when a newer run is pending or rejected; the status may then be out of date.
        Projects without an approved status are listed in without_approved_status."""
        return portfolio_status(current())

    @server.tool(annotations=READ_ONLY)
    def get_project_evidence(project_id: str) -> dict:
        """The approved statuses of one project, newest first, each with its source
        document ID, the quote it rests on (original language and an unchecked English
        translation) and the rationale. Names in quotes are replaced with placeholders.
        superseded_by_newer_run refers to the newest approved status."""
        return project_evidence(current(), project_id)

    return server


if __name__ == "__main__":
    create_server().run()
