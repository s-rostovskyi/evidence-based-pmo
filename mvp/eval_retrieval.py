"""Check retrieval on all 30 synthetic v2 projects.

Run from the repository root: python -m mvp.eval_retrieval

For each project, the question is whether the decisive grid operator e-mail
(reference.decisive_source_id) is among the documents sent to the LLM (hit), and whether
it is the best-ranked document (top 1). Settings: English or multilingual embedding model,
with or without the type filter, and no reranker, the multilingual cross-encoder or the
English cross-encoder. The documents are redacted first, as in the app. No LLM is called.

The results are given for the dev and test projects separately. The default model was
chosen on dev. Reference answers are used only here, never in the workflow.
"""
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mvp.config import ROOT, settings  # noqa: E402
from mvp.eval_pii import compact_json  # noqa: E402
from mvp.pii import directory_from_authors, redact_documents  # noqa: E402
from mvp.retrieval import (CHUNK_OVERLAP, CHUNK_SIZE, CROSS_ENCODERS, EMBEDDINGS, GRID,  # noqa: E402
                           QUERIES, retrieve)

RESULT_FILE = ROOT / "mvp/results/retrieval_check_synthetic.json"
SETTINGS = [(embedding, source_type, reranker)
            for embedding in ("english", "multilingual")
            for source_type in (None, GRID)
            for reranker in ("none", "cross-encoder", "cross-encoder-en")]


def main():
    config = settings()
    cases = json.loads(config.data_file.read_text(encoding="utf-8"))
    directory = directory_from_authors(cases)
    projects = [(case, redact_documents(case, case["documents"], directory)[0])
                for case in cases]
    rows = []
    for embedding, source_type, reranker in SETTINGS:
        counts = {split: {"projects": 0, "hit": 0, "top_1": 0} for split in ("dev", "test")}
        misses, used = [], set()
        for case, documents in projects:
            _, trace = retrieve(case["project_id"], documents, embedding, reranker,
                                source_type, config.retrieve_k, config.rerank_k)
            used.add(trace["reranker"])
            decisive = case["reference"]["decisive_source_id"]
            count = counts[case["split"]]
            count["projects"] += 1
            count["hit"] += decisive in trace["chosen_sources"]
            count["top_1"] += trace["ranked_sources"][:1] == [decisive]
            if decisive not in trace["chosen_sources"]:
                misses.append(case["project_id"])
        rows.append({
            "embedding": embedding, "filter": source_type or "none",
            "reranker": reranker, "reranker_used": ", ".join(sorted(used)),
            **{f"{split}_{name}": f"{c[name]}/{c['projects']}"
               for split, c in counts.items() for name in ("hit", "top_1")},
            "all_hit": f"{sum(c['hit'] for c in counts.values())}/{len(projects)}",
            "missed": misses})
        print(f"{embedding:12} filter={rows[-1]['filter']:28} {reranker:16} "
              f"hit {rows[-1]['all_hit']}  dev top1 {rows[-1]['dev_top_1']}  "
              f"test top1 {rows[-1]['test_top_1']}")
    grid_per_project = [sum(d["type"] == GRID for d in case["documents"]) for case in cases]
    result = {
        "data_label": "synthetic",
        "data_file": config.data_file.relative_to(ROOT).as_posix(),
        "projects": {"dev": sum(c["split"] == "dev" for c in cases),
                     "test": sum(c["split"] == "test" for c in cases)},
        "documents_per_project": [min(len(c["documents"]) for c in cases),
                                  max(len(c["documents"]) for c in cases)],
        "grid_emails_per_project": [min(grid_per_project), max(grid_per_project)],
        "documents_sent_to_llm": config.rerank_k,
        "candidates_per_query": config.retrieve_k,
        "chunks": f"{CHUNK_SIZE} characters, {CHUNK_OVERLAP} overlap",
        "queries": QUERIES,
        "models": {**EMBEDDINGS, **CROSS_ENCODERS},
        "hit": "the decisive grid operator e-mail is among the documents sent to the LLM",
        "top_1": "the decisive e-mail is the best-ranked document",
        "results": rows,
    }
    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    RESULT_FILE.write_text(compact_json(result) + "\n", encoding="utf-8", newline="\n")
    print(f"Saved {RESULT_FILE.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
