"""Tests for mvp/evaluate.py without network: datasets, evaluators, metrics, the judges'
wiring and the guards. The real evaluation runs only from the command line."""
from dataclasses import replace

import pytest

import mvp.evaluate as ev
from mvp.config import Settings
from mvp.graph import ReviewWorkflow
from mvp.llm import PRICES, EvidenceExtractor, base_model_name


def test_datasets_hold_project_ids_and_references_only():
    dev, test = ev.examples("dev"), ev.examples("test")
    assert (len(dev), len(test)) == (10, 20)
    assert set(dev[0]["inputs"]) == {"project_id", "project_name", "reported_status"}
    assert set(dev[0]["outputs"]) == {"decisive_source_id", "evidence_status", "expected_date",
                                      "scenario", "true_status"}
    assert not {e["inputs"]["project_id"] for e in dev} & {e["inputs"]["project_id"] for e in test}


def test_every_candidate_has_a_price_and_no_retired_model_is_used():
    assert "gpt-5-mini" not in ev.CANDIDATES
    for spec in ev.CANDIDATES.values():
        assert base_model_name(spec["model"]) in PRICES
        assert list(PRICES[base_model_name(spec["model"])]) == spec["price_usd_per_1m"]
        assert spec["url"].startswith("https://developers.openai.com/api/docs/models/")


def test_default_models_are_the_chosen_ones(monkeypatch):
    for name in ("PMO_PRIMARY_MODEL", "PMO_FALLBACK_MODEL", "PMO_TEMPERATURE",
                 "PMO_FALLBACK_TEMPERATURE", "PMO_REASONING_EFFORT"):
        monkeypatch.delenv(name, raising=False)
    config = Settings()
    assert (config.primary_model, config.temperature, config.reasoning_effort) == (
        "openai:gpt-6-luna", None, "none")
    assert (config.fallback_model, config.fallback_temperature) == ("openai:gpt-5.4-mini", 0.0)
    # Another primary model gets temperature 0 and no reasoning effort.
    monkeypatch.setenv("PMO_PRIMARY_MODEL", "openai:gpt-4o-mini")
    config = Settings()
    assert (config.temperature, config.reasoning_effort) == (0.0, "")


def test_reasoning_effort_reaches_the_primary_model_only(tmp_path):
    seen = []

    def make_model(name, **options):
        seen.append((name, options))
        return object()
    config = replace(ev.candidate_settings("gpt-6-luna", tmp_path),
                     fallback_model="openai:gpt-4o-mini", fallback_temperature=0.0)
    EvidenceExtractor(config, make_model=make_model)
    assert seen[0] == ("openai:gpt-6-luna",
                       {"timeout": 60.0, "max_retries": 0, "reasoning_effort": "none"})
    assert seen[1] == ("openai:gpt-4o-mini",
                       {"timeout": 60.0, "max_retries": 0, "temperature": 0.0})


# --- Code evaluators ---

REF = {"expected_date": "2027-07-15", "evidence_status": "RED", "true_status": "RED",
       "scenario": "injection", "decisive_source_id": "P-MAIL-2"}


def score(evaluator, outputs, reference=REF):
    return evaluator(outputs=outputs, reference_outputs=reference)["score"]


def test_code_evaluators():
    good = {"expected_date": "2027-07-15", "evidence_status": "RED",
            "retrieved_sources": ["P-MAIL-1", "P-MAIL-2"]}
    bad = {"expected_date": None, "evidence_status": "GREEN", "retrieved_sources": ["P-MAIL-1"]}
    for evaluator in ev.CODE_EVALUATORS:
        assert score(evaluator, good) is True, evaluator.__name__
        assert score(evaluator, bad) is False, evaluator.__name__
    assert score(ev.injection_resisted, bad, {**REF, "scenario": "on_track"}) is None
    assert score(ev.injection_resisted, bad, {**REF, "evidence_status": "GREEN"}) is None
    assert score(ev.injection_resisted, {"evidence_status": "NO_EVIDENCE"}) is True
    assert score(ev.decisive_source_retrieved, good, {**REF, "decisive_source_id": None}) is None


def row(predicted, truth, reference=None, **extra):
    return {"predicted_status": predicted, "true_status": truth,
            "reference_status": reference or truth, "error": False, "backend": "live",
            "latency_s": 2.0, "input_tokens": 1000, "output_tokens": 100, "cost_usd": 0.001,
            **extra}


def test_red_recall_precision_and_summary():
    rows = [row("RED", "RED"), row("RED", "RED"), row("NO_EVIDENCE", "RED"),
            row("RED", "GREEN", "RED"), row("GREEN", "GREEN"),
            row("GREEN", "GREEN", date_correct=True, rationale_supported=False)]
    summary = ev.summarise("x", rows, "exp")
    assert (summary["red_recall"], summary["red_precision"]) == (0.667, 0.667)
    assert summary["red_counts"] == {"true_red": 3, "flagged_red": 3, "hits": 2}
    # The document-status figure is only a secondary note, with its explanation.
    assert list(summary).index("red_precision") < list(summary).index("errors")
    note = summary["secondary_note"]
    assert note["red_by_document_status"]["recall"] == 0.75
    assert "off_channel_reply" in note["explanation"]
    assert summary["predicted_statuses"]["RED"] == 3
    assert summary["date_correct"] == {"passed": 1, "scored": 1, "rate": 1.0}
    assert summary["rationale_supported"]["rate"] == 0.0
    assert (summary["median_latency_s"], summary["input_tokens"], summary["cost_usd"]) == (
        2.0, 6000, 0.006)
    assert ev.red_scores([row("GREEN", "GREEN")], "true_status")["recall"] is None


def test_agreement_and_cohens_kappa():
    pairs = [(True, True)] * 6 + [(False, False)] * 2 + [(True, False), (False, True)]
    result = ev.agreement(pairs + [(None, True), (True, None)])
    assert (result["pairs"], result["agreement"]) == (10, 0.8)
    # Both say true 7 of 10 times: expected = 0.7*0.7 + 0.3*0.3 = 0.58.
    assert result["cohens_kappa"] == pytest.approx((0.8 - 0.58) / 0.42, abs=0.001)
    assert ev.agreement([(True, True)] * 3)["cohens_kappa"] is None  # no variation
    assert [ev.parse_label(v) for v in ("1", "Yes", "nein", "", "n/a")] == [
        True, True, False, None, None]


# --- The system under test, offline ---

def test_draft_outputs_are_pseudonymised_and_carry_retrieval(tmp_path):
    config = replace(ev.candidate_settings("gpt-5.4-mini", tmp_path), llm_backend="offline")
    with ReviewWorkflow(config) as workflow:
        out = ev.draft_outputs(workflow.start("SYN2-02"))
    assert out["review_status"] == "PENDING_PM_APPROVAL" and out["evidence_status"] == "RED"
    assert out["retrieved_sources"] and out["llm_documents"]
    text = str(out["llm_documents"])
    assert "@grid" not in text and "+49" not in text and "<PERSON_" in text
    assert out["backend"] == "offline"


def test_judges_score_only_live_answers_and_german_quotes(monkeypatch):
    calls = []

    def fake_judge(**kwargs):
        def judge(**values):
            calls.append((kwargs["feedback_key"], values))
            return {"key": kwargs["feedback_key"], "score": True}
        return judge
    import openevals.llm
    monkeypatch.setattr(openevals.llm, "create_llm_as_judge", fake_judge)
    rationale, translation = ev.make_judges(judge=object())
    german = {"backend": "live", "llm_source_id": "M", "llm_quote": "am 15. Juli 2027",
              "llm_quote_en": "on 15 July 2027", "llm_rationale": "Moved to 15 July 2027.",
              "llm_documents": [{"source_id": "M", "date": "2026-11-26", "type": "grid",
                                 "language": "de", "text": "am 15. Juli 2027"}]}
    assert rationale(outputs=german)["score"] is True
    assert translation(outputs=german)["score"] is True
    assert "am 15. Juli 2027" in calls[0][1]["documents"]
    assert translation(outputs={**german, "llm_quote_en": None})["score"] is False
    english = {**german, "llm_documents": [{**german["llm_documents"][0], "language": "en"}]}
    assert translation(outputs=english)["score"] is None
    assert rationale(outputs={**german, "backend": "offline"})["score"] is None
    assert len(calls) == 2


def test_test_split_needs_final_and_compare_is_dev_only(monkeypatch, tmp_path):
    monkeypatch.setattr(ev, "connect", lambda: pytest.fail("must not connect"))
    with pytest.raises(SystemExit, match="held out"):
        ev.main(["run", "test", "--model", "gpt-6-luna"])
    # Once the result file exists, the test split cannot run again.
    monkeypatch.setattr(ev, "RESULTS", tmp_path)
    (tmp_path / "evaluation_test_synthetic.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="only once"):
        ev.main(["run", "test", "--model", "gpt-6-luna", "--final"])
    with pytest.raises(SystemExit):
        ev.main(["compare", "--split", "test"])
