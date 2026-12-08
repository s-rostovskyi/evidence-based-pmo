"""Tests for mvp/api.py with FastAPI's TestClient and the offline backend. No network."""
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from mvp.api import NOTE, PENDING, UNAVAILABLE_MESSAGE, create_app
from mvp.config import Settings
from mvp.llm import UNAVAILABLE, EvidenceExtractor, Extraction, no_evidence

GREEN, RED, NO_EVIDENCE, REAL = "SYN2-01", "SYN2-02", "SYN2-06", "SYN2-03"


@pytest.fixture
def config(tmp_path):
    return replace(Settings(), llm_backend="offline", runtime_dir=tmp_path, project_split="",
                   api_key="")


def client_for(config, extractor=None):
    return TestClient(create_app(config, extractor))


@pytest.fixture
def client(config):
    with client_for(config) as client:
        yield client


def test_health_needs_no_key_and_shows_no_secrets(config):
    with client_for(replace(config, api_key="test-key-not-secret")) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "llm_backend": "offline",
                               "llm_circuit_open": False, "data_label": "synthetic"}
    assert "test-key" not in response.text


def test_assess_returns_a_pending_draft_with_its_evidence(client):
    response = client.post("/assess", json={"project_id": RED})
    assert response.status_code == 200
    body = response.json()
    assert body["review_status"] == PENDING and body["note"] == NOTE
    assert (body["evidence_status"], body["buffer_days"]) == ("RED", -20)
    assert body["source_id"].startswith(f"{RED}-MAIL")
    assert "15. Juli 2027" in body["quote"]
    assert body["rationale"] and body["ai_generated"] is True
    assert body["data_label"] == "synthetic" and body["run_id"].startswith(f"{RED}:")


def test_repeated_assess_returns_the_same_draft(client):
    first = client.post("/assess", json={"project_id": GREEN}).json()
    second = client.post("/assess", json={"project_id": GREEN}).json()
    assert first == second


def test_no_evidence_draft_has_no_source(client):
    body = client.post("/assess", json={"project_id": NO_EVIDENCE}).json()
    assert body["evidence_status"] == "NO_EVIDENCE" and body["review_status"] == PENDING
    assert body["source_id"] is None and body["quote"] is None


def test_quotes_and_rationales_keep_their_placeholders(client):
    for project_id in (GREEN, RED, NO_EVIDENCE):
        text = client.post("/assess", json={"project_id": project_id}).text
        assert "@grid" not in text and "+49" not in text


def test_unknown_and_invalid_projects(client):
    response = client.post("/assess", json={"project_id": "SYN2-99"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Unknown project: SYN2-99"}
    for body in ({"project_id": "../etc"}, {"project_id": ""}, {},
                 {"project_id": GREEN, "approve": True}):
        assert client.post("/assess", json=body).status_code == 422


def test_non_synthetic_project_is_refused(config, tmp_path):
    import json
    cases = json.loads(config.data_file.read_text(encoding="utf-8"))
    next(c for c in cases if c["project_id"] == REAL)["data_label"] = "real"
    data_file = tmp_path / "cases_synthetic.json"
    data_file.write_text(json.dumps(cases), encoding="utf-8")
    with client_for(replace(config, data_file=data_file)) as client:
        response = client.post("/assess", json={"project_id": REAL})
    assert response.status_code == 422
    assert response.json() == {"detail": "Only synthetic data is accepted in the MVP."}


def test_the_api_cannot_approve(client):
    paths = {path for path in client.app.openapi()["paths"]}
    assert paths == {"/health", "/assess", "/decisions"}
    run_id = client.post("/assess", json={"project_id": RED}).json()["run_id"]
    for path in ("/approve", "/review", f"/decisions/{run_id}"):
        assert client.post(path, json={"run_id": run_id}).status_code in (404, 405)
    assert client.get("/decisions").json() == []


class OpenCircuit(EvidenceExtractor):
    def circuit_open(self):
        return True

    def extract(self, project, documents):
        raise AssertionError("The model must not be called while the circuit is open")


class Unavailable(EvidenceExtractor):
    def extract(self, project, documents):
        return Extraction(no_evidence(UNAVAILABLE), "unavailable")


@pytest.mark.parametrize("extractor", [OpenCircuit, Unavailable])
def test_503_with_a_plain_message_when_the_llm_is_unavailable(config, extractor):
    with client_for(config, extractor(config)) as client:
        response = client.post("/assess", json={"project_id": RED})
        health = client.get("/health").json()
    assert response.status_code == 503
    assert response.json() == {"detail": UNAVAILABLE_MESSAGE}
    assert health["llm_circuit_open"] is (extractor is OpenCircuit)


def test_real_circuit_breaker_state_is_reported(config):
    extractor = EvidenceExtractor(config)
    extractor.offline = False

    class Client:
        class breaker:
            @staticmethod
            def is_blocking():
                return True
    extractor.clients = [Client()]
    assert extractor.circuit_open() is True
    extractor.clients = []
    assert extractor.circuit_open() is False


def test_api_key_is_required_when_set(config):
    with client_for(replace(config, api_key="test-key-not-secret")) as client:
        for headers in ({}, {"X-API-Key": "wrong"}, {"X-API-Key": ""}):
            assert client.post("/assess", json={"project_id": RED},
                               headers=headers).status_code == 401
            assert client.get("/decisions", headers=headers).status_code == 401
        ok = client.post("/assess", json={"project_id": RED},
                         headers={"X-API-Key": "test-key-not-secret"})
        assert ok.status_code == 200
        assert "test-key" not in ok.text


def test_decisions_leave_out_people_and_review_times(client):
    workflow = client.app.state.workflow
    for project_id, decision in ((RED, "reject"), (GREEN, "approve")):
        run = workflow.start(project_id)
        workflow.open_review(run.run_id)
        workflow.submit_review(run.run_id, decision, "Invented comment", "Invented Reviewer",
                               run.values["run"]["run_at"])
    rows = client.get("/decisions").json()
    assert [(r["project_id"], r["decision"]) for r in rows] in (
        [(RED, "reject"), (GREEN, "approve")], [(GREEN, "approve"), (RED, "reject")])
    text = client.get("/decisions").text
    for private in ("Invented Reviewer", "Invented comment", "reviewer", "comment",
                    "review_opened_at"):
        assert private not in text
    assert [r["project_id"] for r in client.get("/decisions",
                                                params={"project_id": RED}).json()] == [RED]
    assert all(r["uploaded_letter"] is False and r["ai_generated"] is True for r in rows)
    # A decided project cannot get a new pending draft on the same day.
    response = client.post("/assess", json={"project_id": GREEN})
    assert response.status_code == 409 and "already recorded" in response.json()["detail"]


def test_unexpected_errors_have_no_details(config, monkeypatch):
    import mvp.api as api

    def broken(_):
        raise RuntimeError("secret text in C:/private/file")
    monkeypatch.setattr(api, "load_cases", broken)
    with TestClient(create_app(config), raise_server_exceptions=False) as client:
        response = client.post("/assess", json={"project_id": RED})
    assert response.status_code == 500
    assert "secret" not in response.text and "RuntimeError" not in response.text


# The /assess response keeps exactly these keys (recorded on main at eebbe05). The
# reviewer-only provisional basis must never appear here.
ASSESS_KEYS = {"ai_generated", "buffer_days", "data_label", "deadline", "evidence_status",
               "expected_date", "model", "note", "project_id", "project_name", "quote",
               "quote_en", "rationale", "review_status", "run_id", "source_id"}


@pytest.mark.parametrize("project_id", [GREEN, RED, NO_EVIDENCE])
def test_assess_response_keys_are_unchanged(client, project_id):
    assert set(client.post("/assess", json={"project_id": project_id}).json()) == ASSESS_KEYS
