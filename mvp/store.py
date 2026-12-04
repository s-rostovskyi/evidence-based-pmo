"""The decision log (SQLite) and its CSV export for the dashboard.

There is one record per run, and this module never changes or deletes a decision. The
database also checks the review rules, so a faulty caller cannot save an invalid decision.

ai_generated, model and run_id mark the draft fields (status, date, buffer, source, quotes
and rationale) as machine-generated. ai_generated is always true, including when offline
mode was used or the LLM was unavailable. The model field shows which case applies. A
person provides the decision, comment and reviewer.

The reviewer is stored so that each decision can be traced. The system assesses projects,
not people. Do not add fields, views or queries that group or count by reviewer.
One exception: the DPO may run a one-off query by reviewer to answer a data subject
request (see docs/gdpr_documentation.md, section 7). It is not part of the app.
"""
import csv
import io
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from mvp.letters import is_upload

COLUMNS = ("run_id", "project_id", "run_at", "evidence_status", "expected_date", "buffer_days",
           "source_id", "quote", "quote_en", "rationale", "model", "ai_generated", "decision",
           "comment", "reviewer", "review_opened_at", "decided_at")
# The CSV export for Tableau leaves out data about the people who reviewed. The database and
# the Decision log page download keep these columns.
PERSON_COLUMNS = ("comment", "reviewer", "review_opened_at")
EXPORT_COLUMNS = tuple(name for name in COLUMNS if name not in PERSON_COLUMNS)

REPORT_SECTIONS = {"RED": "At risk", "AMBER": "At risk", "NO_EVIDENCE": "No evidence",
                   "GREEN": "On track"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
    run_id TEXT PRIMARY KEY NOT NULL CHECK (trim(run_id) <> ''),
    project_id TEXT NOT NULL,
    run_at TEXT NOT NULL,
    evidence_status TEXT NOT NULL
        CHECK (evidence_status IN ('RED', 'AMBER', 'GREEN', 'NO_EVIDENCE')),
    expected_date TEXT,
    buffer_days INTEGER,
    source_id TEXT,
    quote TEXT,
    quote_en TEXT,
    rationale TEXT,
    model TEXT NOT NULL CHECK (trim(model) <> ''),
    ai_generated INTEGER NOT NULL CHECK (ai_generated = 1),
    decision TEXT NOT NULL CHECK (decision IN ('approve', 'reject')),
    comment TEXT NOT NULL,
    reviewer TEXT NOT NULL CHECK (trim(reviewer) <> ''),
    review_opened_at TEXT NOT NULL,
    decided_at TEXT NOT NULL CHECK (decided_at >= review_opened_at),
    CHECK (trim(comment) <> '' OR (decision = 'approve' AND evidence_status <> 'RED'))
);
CREATE TABLE IF NOT EXISTS review_openings (
    run_id TEXT PRIMARY KEY NOT NULL,
    opened_at TEXT NOT NULL
);
"""


class DecisionExists(Exception):
    """A different decision is already recorded for this run."""


def report_section(evidence_status, decision):
    """The CEO report section. Rejected drafts have none, because only approved statuses
    may reach the CEO."""
    return REPORT_SECTIONS[evidence_status] if decision == "approve" else ""


def csv_value(value):
    """Prepare a value for the CSV file. Text that a spreadsheet could run as a formula gets
    a leading apostrophe, because quotes come from external e-mails. The database keeps the
    original text."""
    if value is None:
        return ""
    if isinstance(value, str) and re.match(r"[\t\r\n]|\s*[=+\-@]", value):
        return "'" + value
    return value


def to_csv(rows, columns=COLUMNS):
    """Return decision records as CSV text, with the report section added."""
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow([*columns, "report_section"])
    for row in rows:
        section = report_section(row["evidence_status"], row["decision"])
        values = {**row, "ai_generated": "true"}
        writer.writerow([csv_value(values[name]) for name in columns] + [section])
    return output.getvalue()


class DecisionStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db:
            db.executescript(SCHEMA)

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def open_review(self, run_id, opened_at):
        """Save when the review was first opened. Later calls do not change the time."""
        with closing(self._connect()) as db, db:
            db.execute("INSERT OR IGNORE INTO review_openings VALUES (?, ?)",
                       (run_id, opened_at))

    def clear_opening(self, run_id):
        """Forget the opening time when a draft is replaced."""
        with closing(self._connect()) as db, db:
            db.execute("DELETE FROM review_openings WHERE run_id = ?", (run_id,))

    def review_opened_at(self, run_id):
        with closing(self._connect()) as db:
            row = db.execute("SELECT opened_at FROM review_openings WHERE run_id = ?",
                             (run_id,)).fetchone()
        return row["opened_at"] if row else None

    def get(self, run_id):
        with closing(self._connect()) as db:
            row = db.execute("SELECT * FROM decisions WHERE run_id = ?", (run_id,)).fetchone()
        return dict(row) if row else None

    def all(self):
        """All decisions, oldest run first."""
        with closing(self._connect()) as db:
            return [dict(row) for row in db.execute(
                "SELECT * FROM decisions ORDER BY run_at, run_id")]

    def record(self, decision):
        """Add a decision. Saving the same record again after a crash has no effect. A
        different decision for the same run raises DecisionExists."""
        record = {**{name: decision[name] for name in COLUMNS}, "ai_generated": 1}
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT * FROM decisions WHERE run_id = ?",
                             (record["run_id"],)).fetchone()
            if row is None:
                db.execute(f"INSERT INTO decisions ({', '.join(COLUMNS)}) "
                           f"VALUES ({', '.join(':' + name for name in COLUMNS)})", record)
            elif dict(row) != record:
                raise DecisionExists(record["run_id"])

    def export_csv(self, path):
        """Write the decisions to the CSV file for Tableau. The old file is replaced only
        when the new one is complete. Runs with an uploaded letter stay in the database but
        are left out: the letter is not stored, and they are not project statuses. The
        reviewer, comment and review time are left out too (EXPORT_COLUMNS)."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        content = to_csv([row for row in self.all() if not is_upload(row["run_id"])],
                         EXPORT_COLUMNS)
        temporary = path.with_name(path.name + ".tmp")
        try:
            # utf-8-sig lets Excel read German characters correctly.
            temporary.write_bytes(content.encode("utf-8-sig"))
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
