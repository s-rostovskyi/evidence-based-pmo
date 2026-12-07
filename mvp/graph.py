"""The review workflow as a LangGraph state machine.

load_project -> redact_pii -> retrieve -> extract -> check_and_score -> human_review
-> record_decision

The workflow stops at human_review until a project manager decides. The checkpoint is
saved in SQLite, so an open review survives a restart. Nothing is added to the decision
log without a valid review.

redact_pii replaces names, e-mail addresses, phone numbers and IBANs with placeholders
(see mvp/pii.py). retrieve chooses the documents for the LLM (see mvp/retrieval.py), but
the rules always check all documents. The MVP accepts only synthetic data.

Original documents are kept in raw_documents, which LangGraph never saves to disk. All
later steps use the output of redact_pii: the LLM sees only redacted text, and the rules
check quotes against it. The placeholder mapping is not saved either.

A project manager can also check a new letter (check_letter). It is passed in uploaded,
which is never saved either, and is added to the project's documents for that run only.

Keep LangSmith tracing off. Traces contain the input and output of every step, and the
output of load_project holds the original documents.
"""
import json
import logging
import operator
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated, TypedDict

from langgraph.channels import UntrackedValue
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from mvp import retrieval
from mvp.letters import UPLOAD_PREFIX
from mvp.llm import UNAVAILABLE, EvidenceExtractor
from mvp.pii import directory_from_authors, redact_documents
from mvp.rules import check_evidence
from mvp.store import DecisionStore

log = logging.getLogger(__name__)

# Reference answers and the dev/test split are left out, so they never enter the workflow.
PROJECT_FIELDS = ("project_id", "project_name", "technology", "capacity_mw", "deadline",
                  "planned_commissioning_date", "reported_status", "data_label")
# Shown in the model field when no AI model produced the draft.
NO_MODEL = {"offline": "none (offline text patterns)", "unavailable": f"none ({UNAVAILABLE})"}


class State(TypedDict, total=False):
    run: dict  # run_id, run_at, model, backend, tokens and cost
    raw_documents: Annotated[list, UntrackedValue]  # never saved
    uploaded: Annotated[list, UntrackedValue]  # a new letter for this run only, never saved
    project: dict
    documents: list  # all documents after redact_pii, used by the rules
    llm_documents: list  # the documents sent to the LLM
    evidence: dict
    status: dict
    retrieval_trace: dict
    pii_summary: dict
    review: dict  # decision, comment, reviewer, timestamp
    errors: Annotated[list[str], operator.add]


class WorkflowError(ValueError):
    """The run cannot start. The message is safe to show to users."""


class ReviewError(Exception):
    """The review is not valid or not open. The message is safe to show to users."""


def utc_now():
    return datetime.now(timezone.utc)


def timestamp(moment):
    return moment.isoformat(timespec="milliseconds")


def text(value):
    return value.strip() if isinstance(value, str) else ""


def review_problem(answer, evidence_status):
    """Return why the review is not valid, or None if it is valid.

    This must depend only on its arguments. LangGraph replays earlier answers when a review
    continues. If the result could change over time, an answer that was refused before could
    be accepted later.
    """
    if not isinstance(answer, dict) or answer.get("decision") not in ("approve", "reject"):
        return "The decision must be 'approve' or 'reject'"
    no_name = not text(answer.get("reviewer"))
    no_comment = not text(answer.get("comment")) and (answer["decision"] == "reject"
                                                      or evidence_status == "RED")
    # Both problems in one message, so the reviewer does not fix one and then meet the other.
    if no_name and no_comment:
        return "Add a comment and your name to record the decision"
    if no_name:
        return "Enter your name to record the decision"
    if no_comment:
        if answer["decision"] == "reject":
            return "Add a comment to reject this status"
        return "Add a comment to approve a RED status"
    return None


def load_cases(config):
    """Read the projects and their original documents, without the reference answers. If
    PMO_PROJECT_SPLIT is set, only projects of that split are returned. The split is used
    only for this choice and is not passed on."""
    cases = json.loads(config.data_file.read_text(encoding="utf-8"))
    return {case["project_id"]: {
        "project": {name: case[name] for name in PROJECT_FIELDS},
        "documents": case["documents"]} for case in cases
        if not config.project_split or case["split"] == config.project_split}


def redact_case(config, project, documents):
    """Return (documents for the later steps, pseudonymiser or None).

    The deny-list is the demo stand-in for a contacts directory: all author names in the
    synthetic data file. The same input always gives the same placeholders, so the app can
    call this again to show the original text to the reviewer.
    """
    if not config.redact_pii:
        return documents, None
    cases = json.loads(config.data_file.read_text(encoding="utf-8"))
    return redact_documents(project, documents, directory_from_authors(cases))


def build_graph(config, extractor, store, checkpointer, now=utc_now):
    def load_project(state):
        project_id = state["project"]["project_id"]
        case = load_cases(config).get(project_id)
        if case is None:
            shown = f" in the {config.project_split} split" if config.project_split else ""
            raise WorkflowError(f"Unknown project{shown}: {project_id}")
        return {"project": case["project"],
                "raw_documents": case["documents"] + list(state.get("uploaded") or [])}

    def redact_pii(state):
        if state["project"]["data_label"] != "synthetic":
            raise WorkflowError("Only synthetic data is accepted in the MVP")
        documents, pseudonymiser = redact_case(config, state["project"],
                                               state["raw_documents"])
        if pseudonymiser is None:
            return {"documents": documents, "pii_summary": {"applied": False}}
        # Only the counts are saved, never the mapping.
        return {"documents": documents,
                "pii_summary": {"applied": True, "counts": pseudonymiser.summary()}}

    def retrieve(state):
        source_type = None if config.retrieval_filter == "none" else config.retrieval_filter
        try:
            chosen, trace = retrieval.retrieve(
                state["project"]["project_id"], state["documents"], config.embedding,
                config.reranker, source_type, config.retrieve_k, config.rerank_k)
        except Exception as error:  # for example, the embedding model cannot load
            # Sending all documents costs more tokens but loses no evidence.
            log.warning("Retrieval failed, sending all documents: error=%s",
                        type(error).__name__)
            return {"llm_documents": state["documents"],
                    "retrieval_trace": {"applied": False, "error": type(error).__name__}}
        return {"llm_documents": chosen, "retrieval_trace": trace}

    def extract(state):
        result = extractor.extract(state["project"], state["llm_documents"])
        run = {**state["run"], "backend": result.backend,
               "model": result.model or NO_MODEL[result.backend],
               "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
               "cost_usd": result.cost_usd}
        return {"evidence": result.evidence.model_dump(), "run": run,
                "errors": [UNAVAILABLE] if result.backend == "unavailable" else []}

    def check_and_score(state):
        # The rules need all documents, so they can find a newer e-mail that retrieval missed.
        return {"status": check_evidence(state["project"], state["documents"],
                                         state["evidence"], config.red_below,
                                         config.amber_below)}

    def human_review(state):
        # This step starts again from the top each time the review continues, so it must not
        # write anything before the review is valid.
        problem = None
        while True:
            answer = interrupt({
                "run_id": state["run"]["run_id"], "project": state["project"],
                "draft_status": state["status"], "ai_generated": True,
                "model": state["run"]["model"], "problem": problem})
            problem = review_problem(answer, state["status"]["evidence_status"])
            if problem is None:
                return {"review": {"decision": answer["decision"],
                                   "comment": text(answer.get("comment")),
                                   "reviewer": text(answer["reviewer"]),
                                   "timestamp": timestamp(now())}}

    def record_decision(state):
        run, status, review = state["run"], state["status"], state["review"]
        decided_at = review["timestamp"]
        # If the UI did not save when the review was opened, the review time is 0 seconds.
        # This shows up as a warning sign instead of hiding a missing value.
        opened_at = min(store.review_opened_at(run["run_id"]) or decided_at, decided_at)
        store.record({
            "run_id": run["run_id"], "project_id": state["project"]["project_id"],
            "run_at": run["run_at"], "model": run["model"], "ai_generated": True,
            **{name: status[name] for name in ("evidence_status", "expected_date",
                                               "buffer_days", "source_id", "quote", "quote_en",
                                               "rationale")},
            "decision": review["decision"], "comment": review["comment"],
            "reviewer": review["reviewer"], "review_opened_at": opened_at,
            "decided_at": decided_at})
        try:
            store.export_csv(config.export_file)
        except OSError as error:  # for example, the CSV file is open in another program
            log.warning("CSV export failed: error=%s", type(error).__name__)
            return {"errors": ["CSV export failed"]}
        return {}

    graph = StateGraph(State)
    steps = [load_project, redact_pii, retrieve, extract, check_and_score, human_review,
             record_decision]
    previous = START
    for step in steps:
        graph.add_node(step.__name__, step)
        graph.add_edge(previous, step.__name__)
        previous = step.__name__
    graph.add_edge(previous, END)
    return graph.compile(checkpointer=checkpointer)


@dataclass(frozen=True)
class Run:
    run_id: str
    next_step: str | None  # None when the run is finished
    values: dict
    request: dict | None  # what the reviewer needs to decide

    @property
    def is_open(self):
        return self.request is not None


class ReviewWorkflow:
    """Starts runs and handles reviews. Keep one instance per process, and close it when
    finished."""

    def __init__(self, config, extractor=None, now=utc_now):
        self.config, self.now = config, now
        self.store = DecisionStore(config.db_file)
        config.checkpoint_file.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(config.checkpoint_file, check_same_thread=False)
        self._checkpointer = SqliteSaver(self._connection)
        self._checkpointer.setup()
        self._lock = threading.RLock()
        self.graph = build_graph(config, extractor or EvidenceExtractor(config), self.store,
                                 self._checkpointer, now)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        self._connection.close()

    @staticmethod
    def _thread(run_id):
        return {"configurable": {"thread_id": run_id}}

    def get(self, run_id):
        """Return the run, or None if it has no checkpoint."""
        state = self.graph.get_state(self._thread(run_id))
        if not state.values:
            return None
        return Run(run_id, state.next[0] if state.next else None, state.values,
                   state.interrupts[0].value if state.interrupts else None)

    def runs(self):
        """All runs that have a checkpoint."""
        with self._lock:
            run_ids = sorted({item.config["configurable"]["thread_id"]
                              for item in self._checkpointer.list(None)})
            return [run for run_id in run_ids if (run := self.get(run_id))]

    def open_runs(self):
        """All runs that are waiting for a review, including runs from earlier days."""
        return [run for run in self.runs() if run.is_open]

    def open_run_ids(self):
        return [run.run_id for run in self.open_runs()]

    def finish_recording(self):
        """Record decisions that were confirmed but not saved, for example after a crash."""
        with self._lock:
            for run in self.runs():
                if run.next_step == "record_decision":
                    self.graph.invoke(None, self._thread(run.run_id), durability="sync")

    def _can_be_replaced(self, run):
        """An open draft can be replaced if the LLM was unavailable, or if it was made in
        offline mode and the app now uses the LLM."""
        backend = run.values["run"]["backend"]
        return run.is_open and (backend == "unavailable" or (
            backend == "offline" and self.config.llm_backend == "live"))

    def start(self, project_id, run_date=None):
        """Create a draft and stop for the review. There is one run per project and UTC day.
        If it already exists, it is returned, and the LLM is not called again. The exception
        is a draft that can be replaced (see _can_be_replaced)."""
        started = self.now()
        run_id = f"{project_id}:{(run_date or started.date()).isoformat()}"
        with self._lock:
            run = self.get(run_id)
            if run and run.next_step == "record_decision":
                # The review was saved, but the decision may not have been recorded.
                self.graph.invoke(None, self._thread(run_id), durability="sync")
                return self.get(run_id)
            if run and (run.is_open or run.next_step is None) and not self._can_be_replaced(run):
                return run
            if self.store.get(run_id):
                raise ReviewError(f"A decision is already recorded for {run_id}")
            # Remove the old draft or a run that did not finish. The review time starts again.
            self._checkpointer.delete_thread(run_id)
            self.store.clear_opening(run_id)
            return self._new_run(run_id, project_id, started)

    def check_letter(self, project_id, letter):
        """Create a draft from the project's documents plus a new letter (see
        mvp/letters.py). This is a separate run with the ID <project>:UPLOAD-<time>, so the
        decision log shows that a letter was uploaded. The original letter is not saved; the
        checkpoint keeps only its redacted text, as for all documents. Each letter gets its
        own run, which is never replaced."""
        started = self.now()
        run_id = f"{project_id}:{letter['source_id']}"
        if not letter["source_id"].startswith(UPLOAD_PREFIX):
            raise WorkflowError("An uploaded letter needs an upload source ID")
        with self._lock:
            if self.get(run_id) or self.store.get(run_id):
                raise ReviewError("This letter was already checked. Open its draft on the Project "
                                  "review page")
            return self._new_run(run_id, project_id, started, [letter])

    def _new_run(self, run_id, project_id, started, uploaded=()):
        try:
            # "exit" saves only when the run stops, not after every step.
            self.graph.invoke({"run": {"run_id": run_id, "run_at": timestamp(started)},
                               "project": {"project_id": project_id}, "errors": [],
                               "uploaded": list(uploaded)},
                              self._thread(run_id), durability="exit")
        except Exception:
            self._checkpointer.delete_thread(run_id)
            raise
        return self.get(run_id)

    def _open_run(self, run_id):
        run = self.get(run_id)
        if run is None or not run.is_open:
            raise ReviewError(f"There is no open review for {run_id}")
        return run

    def open_review(self, run_id):
        """Call this when the reviewer opens the draft. Only the first time is saved."""
        with self._lock:
            run = self._open_run(run_id)
            self.store.open_review(run_id, timestamp(self.now()))
            return run

    def submit_review(self, run_id, decision, comment="", reviewer="", run_at=None):
        """Check the review, continue the run and record the decision.

        run_at is the creation time of the draft that the reviewer saw. The UI must pass it,
        so a decision cannot apply to a newer draft that the reviewer has not seen."""
        answer = {"decision": decision, "comment": comment, "reviewer": reviewer}
        with self._lock:
            run = self._open_run(run_id)
            if run_at is not None and run_at != run.values["run"]["run_at"]:
                raise ReviewError("This draft has been replaced. Check the new draft first")
            # human_review checks this too. Checking here keeps invalid reviews out of the
            # checkpoint.
            problem = review_problem(answer, run.values["status"]["evidence_status"])
            if problem:
                raise ReviewError(problem)
            self.graph.invoke(Command(resume=answer), self._thread(run_id), durability="sync")
            return self.get(run_id)
