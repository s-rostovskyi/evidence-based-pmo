"""A small HTTP API for the review workflow. Run from the repository root:

    uvicorn mvp.api:app --host 127.0.0.1 --port 8000

POST /assess runs the workflow up to human_review and returns the draft. Every draft is
marked PENDING_PM_APPROVAL. The API cannot approve or reject: a project manager decides in
the review app (streamlit run mvp/app.py), which uses the same decision log.

- Only synthetic data is accepted, as in the app.
- Quotes and rationales are returned as the LLM saw them, with placeholders such as
  <PERSON_1> instead of personal data. The original names are shown only in the app.
- GET /decisions leaves out the reviewer, the comment and the review times. The system
  assesses projects, not people.
- If PMO_API_KEY is set, every request except /health must send it in the X-API-Key header.
  There is no other sign-in, so keep the API on 127.0.0.1. If n8n ever calls it, store the
  key in an n8n credential, not in an environment variable or the workflow file.
- Error responses contain plain messages only, never error details.

Use one API process per runtime folder. The app and the API can share the folder, but two
API processes would each have their own lock, budget and circuit breaker.
"""
import hmac
import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field

from mvp.config import settings
from mvp.graph import ReviewError, ReviewWorkflow, WorkflowError, load_cases
from mvp.letters import is_upload
from mvp.llm import EvidenceExtractor

log = logging.getLogger(__name__)

PENDING = "PENDING_PM_APPROVAL"
NOTE = ("AI-drafted. A project manager must approve or reject this draft in the review app. "
        "The API cannot approve.")
UNAVAILABLE_MESSAGE = "The AI service is unavailable. Try again later."
Status = Literal["RED", "AMBER", "GREEN", "NO_EVIDENCE"]


# --- Models ---

class AssessRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,40}$", examples=["SYN2-01"])


class DraftStatus(BaseModel):
    """A draft that waits for a project manager. It is never an approved status."""
    run_id: str
    project_id: str
    project_name: str
    review_status: Literal["PENDING_PM_APPROVAL"] = PENDING
    evidence_status: Status
    expected_date: str | None
    buffer_days: int | None
    deadline: str
    source_id: str | None
    quote: str | None = Field(description="Original-language quote, with placeholders")
    quote_en: str | None = Field(description="Machine translation, not checked")
    rationale: str | None
    model: str
    ai_generated: Literal[True] = True
    data_label: Literal["synthetic"] = "synthetic"
    note: str = NOTE


class Decision(BaseModel):
    """A recorded decision, without the reviewer, comment or review times."""
    run_id: str
    project_id: str
    run_at: str
    evidence_status: Status
    expected_date: str | None
    buffer_days: int | None
    source_id: str | None
    quote: str | None
    quote_en: str | None
    rationale: str | None
    model: str
    ai_generated: Literal[True] = True
    decision: Literal["approve", "reject"]
    decided_at: str
    uploaded_letter: bool


class Health(BaseModel):
    status: Literal["ok"] = "ok"
    llm_backend: str
    llm_circuit_open: bool
    data_label: Literal["synthetic"] = "synthetic"


class Problem(BaseModel):
    detail: str


# --- App ---

def create_app(config=None, extractor=None):
    """config and extractor are for tests. By default, the settings come from the
    environment when the API starts."""

    @asynccontextmanager
    async def lifespan(app):
        current = config or settings()
        app.state.config = current
        app.state.extractor = extractor or EvidenceExtractor(current)
        app.state.workflow = ReviewWorkflow(current, app.state.extractor)
        try:
            yield
        finally:
            app.state.workflow.close()

    app = FastAPI(title="Evidence-Based PMO API", version="0.1.0", lifespan=lifespan,
                  description="Drafts project statuses from synthetic documents. A project "
                              "manager approves every status in the review app.")
    key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

    def check_key(request: Request, key: str | None = Security(key_header)):
        expected = request.app.state.config.api_key
        if expected and not (key and hmac.compare_digest(key.encode(), expected.encode())):
            raise HTTPException(401, "A valid X-API-Key header is required.")

    @app.exception_handler(Exception)
    async def plain_error(request, error):
        log.error("API error: error=%s", type(error).__name__)
        return JSONResponse({"detail": "Something went wrong. Check the server log."}, 500)

    @app.get("/health", response_model=Health)
    def health(request: Request):
        state = request.app.state
        return Health(llm_backend=state.config.llm_backend,
                      llm_circuit_open=state.extractor.circuit_open())

    @app.post("/assess", response_model=DraftStatus, dependencies=[Depends(check_key)],
              responses={401: {"model": Problem}, 404: {"model": Problem},
                         409: {"model": Problem}, 503: {"model": Problem}})
    def assess(body: AssessRequest, request: Request):
        """Create today's draft for a project, or return the open draft if it exists.
        Each project gets one draft per UTC day, so a repeated call does not call the LLM
        again."""
        state = request.app.state
        cases = load_cases(state.config)
        if body.project_id not in cases:
            raise HTTPException(404, f"Unknown project: {body.project_id}")
        if state.extractor.circuit_open():
            raise HTTPException(503, UNAVAILABLE_MESSAGE)
        try:
            run = state.workflow.start(body.project_id)
        except ReviewError as error:
            raise HTTPException(409, f"{error}.") from None
        except WorkflowError as error:
            raise HTTPException(422, f"{error}.") from None
        if run is None or not run.is_open:
            raise HTTPException(409, "A decision is already recorded for this project today. "
                                     "See GET /decisions.")
        if run.values["run"]["backend"] == "unavailable":
            raise HTTPException(503, UNAVAILABLE_MESSAGE)
        project, status = run.values["project"], run.values["status"]
        return DraftStatus(
            run_id=run.run_id, project_id=project["project_id"],
            project_name=project["project_name"], deadline=project["deadline"],
            model=run.values["run"]["model"],
            **{name: status[name] for name in ("evidence_status", "expected_date",
                                               "buffer_days", "source_id", "quote",
                                               "quote_en", "rationale")})

    @app.get("/decisions", response_model=list[Decision], dependencies=[Depends(check_key)],
             responses={401: {"model": Problem}})
    def decisions(request: Request, project_id: str | None = None):
        """All recorded decisions, oldest run first. Filter by project only; there is no
        filter by reviewer."""
        rows = request.app.state.workflow.store.all()
        return [Decision(**{name: row[name] for name in Decision.model_fields
                            if name not in ("uploaded_letter", "ai_generated")},
                         uploaded_letter=is_upload(row["run_id"]))
                for row in rows if project_id is None or row["project_id"] == project_id]

    return app


app = create_app()
