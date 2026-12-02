"""Tests for retrieval. They use the local models, which must already be downloaded.

The corpus check uses only the synthetic dev projects. mvp/eval_retrieval.py reports on all
30.
"""
import json
from dataclasses import replace

import pytest

import mvp.retrieval as retrieval
from mvp.config import ROOT, Settings
from mvp.eval_retrieval import RESULT_FILE
from mvp.retrieval import GRID, chunk_documents, rerank, retrieve

GERMAN = ("Ihr Termin am 4. Oktober 2027 kann leider nicht gehalten werden. Die "
          "Inbetriebnahme wird auf den 4. Dezember 2027 verschoben.\n\nMit freundlichen "
          "Grüßen\n<PERSON_1>\nExample Grid North")
ROUTINE = ("Vielen Dank für den Entwurf des Schutzkonzepts. Bitte senden Sie uns die "
           "Zählerunterlagen bis zum 20. Dezember 2026.\n\nMit freundlichen Grüßen\n<PERSON_1>")
REPORT = ("Week 40 report for Project Aster. Overall status GREEN. The baseline plan shows "
          "commissioning on 4 October 2027. Module delivery is on schedule.")


def document(source_id, text, date, kind=GRID, language="de"):
    return {"source_id": source_id, "date": date, "type": kind, "language": language,
            "organisation": "Example Grid North", "text": text}


DOCUMENTS = [document("P-MAIL-2", GERMAN, "2026-11-26"),
             document("P-MAIL-1", ROUTINE, "2026-11-12"),
             document("P-REPORT-1", REPORT, "2026-11-20", "weekly project report", "en")]


@pytest.fixture(scope="module")
def cases():
    return json.loads((ROOT / "data/project_documents_v2_synthetic.json")
                      .read_text(encoding="utf-8"))


def test_chunks_are_small_overlap_and_keep_metadata():
    long_text = " ".join(f"Satz {n} über die Inbetriebnahme." for n in range(60))
    chunks = chunk_documents("P", [document("P-MAIL-9", long_text, "2026-11-01")])
    assert len(chunks) > 3
    assert all(len(c["text"]) <= 300 for c in chunks)
    assert chunks[0]["text"][-30:] in long_text and chunks[1]["text"][:20] in chunks[0]["text"]
    assert chunks[0]["metadata"] == {"project_id": "P", "source_id": "P-MAIL-9",
                                     "type": GRID, "date": "2026-11-01"}
    assert len({c["id"] for c in chunks}) == len(chunks)


def test_filter_keeps_only_grid_operator_documents_sorted_by_date():
    chosen, trace = retrieve("P", DOCUMENTS, reranker="none")
    assert [d["source_id"] for d in chosen] == ["P-MAIL-1", "P-MAIL-2"]
    assert trace["source_filter"] == GRID and trace["reranker"] == "none"
    assert trace["ranked_sources"][0] == "P-MAIL-2"  # the German commissioning e-mail


def test_without_filter_all_types_can_be_chosen_and_top_n_is_kept():
    chosen, trace = retrieve("P", DOCUMENTS, reranker="none", source_type=None, top_n=2)
    assert len(chosen) == 2 and trace["source_filter"] == "none"
    assert [d["date"] for d in chosen] == sorted(d["date"] for d in chosen)


def test_trace_holds_ids_and_model_names_but_no_text():
    _, trace = retrieve("P", DOCUMENTS)
    assert trace["reranker"] == "cross-encoder"
    assert trace["embedding"] == retrieval.EMBEDDINGS["multilingual"]
    dumped = json.dumps(trace, ensure_ascii=False)
    assert "Inbetriebnahme" not in dumped and "PERSON" not in dumped


def test_english_embedding_model_also_works():
    chosen, trace = retrieve("P", DOCUMENTS, embedding="english", reranker="none")
    assert {d["source_id"] for d in chosen} == {"P-MAIL-1", "P-MAIL-2"}
    assert "all-MiniLM-L6-v2" in trace["embedding"]


def test_no_grid_operator_documents_gives_an_empty_choice():
    chosen, trace = retrieve("P", DOCUMENTS[2:], reranker="none")
    assert chosen == [] and trace["candidates"] == 0


# --- Reranking ---

def candidates():
    return [{"id": str(n), "text": text, "metadata": {}, "distance": n / 10}
            for n, text in enumerate(["routine", "commissioning moved", "other"])]


def test_reranker_that_cannot_load_keeps_the_vector_order(monkeypatch):
    def fails(name):
        raise OSError("model not found")
    monkeypatch.setattr(retrieval, "_cross_encoder", fails)
    ranked, used = rerank(candidates(), "auto")
    assert used == "none" and [c["id"] for c in ranked] == ["0", "1", "2"]


def test_cohere_is_tried_only_with_a_key_and_falls_back_to_the_local_model(monkeypatch):
    class Fake:
        def predict(self, pairs):
            return [len(text) for _, text in pairs]
    calls = []
    monkeypatch.setattr(retrieval, "_cross_encoder", lambda name: Fake())
    monkeypatch.setattr(retrieval, "_cohere_scores", lambda c: calls.append(1) or 1 / 0)
    assert rerank(candidates(), "auto")[1] == "cross-encoder" and calls == []
    monkeypatch.setenv("COHERE_API_KEY", "not-a-key")
    ranked, used = rerank(candidates(), "auto")
    assert calls == [1] and used == "cross-encoder"
    assert ranked[0]["text"] == "commissioning moved"


def test_unknown_reranker_and_settings_are_refused(monkeypatch):
    with pytest.raises(ValueError):
        rerank(candidates(), "magic")
    for name, value in (("PMO_RERANKER", "magic"), ("PMO_EMBEDDING", "klingon")):
        monkeypatch.setenv(name, value)
        with pytest.raises(ValueError):
            Settings()
        monkeypatch.delenv(name)


# --- Synthetic dev projects ---

def test_default_settings_find_the_decisive_email_in_every_dev_project(cases):
    for case in (c for c in cases if c["split"] == "dev"):
        _, trace = retrieve(case["project_id"], case["documents"])
        assert case["reference"]["decisive_source_id"] in trace["chosen_sources"], case["project_id"]


def test_result_file_is_small_and_labelled():
    result = json.loads(RESULT_FILE.read_text(encoding="utf-8"))
    assert RESULT_FILE.stat().st_size < 20_000
    assert result["data_label"] == "synthetic"
    default = next(r for r in result["results"] if r["embedding"] == "multilingual"
                   and r["filter"] == GRID and r["reranker"] == "cross-encoder")
    assert default["all_hit"] == "30/30"


# --- In the workflow ---

def test_workflow_falls_back_to_all_documents_if_retrieval_fails(tmp_path, monkeypatch):
    from mvp.graph import ReviewWorkflow
    from mvp.llm import EvidenceExtractor

    def fails(*args, **kwargs):
        raise OSError("model not found")
    monkeypatch.setattr(retrieval, "retrieve", fails)
    config = replace(Settings(), llm_backend="offline", runtime_dir=tmp_path)
    seen = {}

    class Recording(EvidenceExtractor):
        def extract(self, project, documents):
            seen["documents"] = documents
            return super().extract(project, documents)
    with ReviewWorkflow(config, Recording(config)) as workflow:
        run = workflow.start("SYN2-01")
    assert run.values["retrieval_trace"] == {"applied": False, "error": "OSError"}
    assert len(seen["documents"]) == len(run.values["documents"])
