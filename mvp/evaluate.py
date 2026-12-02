"""Round 2 evaluation of the MVP workflow in LangSmith. Synthetic data only.

Run from the repository root:

    python -m mvp.evaluate compare                  # dev split, all candidate models
    python -m mvp.evaluate run dev --model gpt-5.4-mini
    python -m mvp.evaluate labels --model gpt-5.4-mini    # CSV for hand-labelling
    python -m mvp.evaluate agreement --model gpt-5.4-mini # after the CSV is labelled
    python -m mvp.evaluate run test --model <chosen> --final   # held-out set, once

Each example runs the whole graph (redaction, retrieval, extraction, rules) up to the
review, with a fresh runtime folder, and stops there. Nothing is approved.

What reaches LangSmith: the project ID and reference answer (dataset), and the draft with
the pseudonymised documents that the LLM saw (run outputs, for the judges). The graph's own
steps are not traced, because load_project holds the original synthetic documents. The EU
endpoint is used unless LANGSMITH_ENDPOINT is set, as in langsmith/run_evaluation.py.

The held-out test split is never used to compare models or tune prompts. "compare" runs on
dev only, and a test run needs --final.
"""
import argparse
import csv
import json
import os
import statistics
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

from mvp.config import ROOT, Settings

DATA_FILE = ROOT / "data/project_documents_v2_synthetic.json"
RESULTS = ROOT / "mvp/results"
DATASETS = {"dev": "evidence-based-pmo-v2-dev", "test": "evidence-based-pmo-v2-test"}
EU_ENDPOINT = "https://eu.api.smith.langchain.com"
CHECKED = "2026-12-02"
DEPRECATIONS_URL = "https://developers.openai.com/api/docs/deprecations"

# Candidates. Facts from OpenAI's model pages, checked on CHECKED. Prices in USD per 1M
# tokens (input, output). gpt-5-mini is not a candidate: shutdown on 2026-12-11.
CANDIDATES = {
    "gpt-4o-mini": {
        "model": "openai:gpt-4o-mini", "temperature": 0.0, "reasoning_effort": "",
        "price_usd_per_1m": [0.15, 0.60], "structured_outputs": True,
        "status": "Deprecated. Shutdown 2027-01-14; OpenAI lists gpt-6-luna as replacement",
        "url": "https://developers.openai.com/api/docs/models/gpt-4o-mini"},
    "gpt-5.4-mini": {
        "model": "openai:gpt-5.4-mini", "temperature": 0.0, "reasoning_effort": "",
        "price_usd_per_1m": [0.75, 4.50], "structured_outputs": True,
        "status": ("Not deprecated. Only its use with EU data residency and the fast or "
                   "priority tier is deprecated (2027-01-11); not used here"),
        "url": "https://developers.openai.com/api/docs/models/gpt-5.4-mini"},
    "gpt-6-luna": {
        "model": "openai:gpt-6-luna", "temperature": None, "reasoning_effort": "none",
        "price_usd_per_1m": [0.10, 0.50], "structured_outputs": True,
        "status": ("Not deprecated. Rejects temperature 0, so reasoning effort 'none' is "
                   "used; cache writes cost USD 0.125 per 1M tokens"),
        "url": "https://developers.openai.com/api/docs/models/gpt-6-luna"},
    "gpt-6-luna-medium": {
        "model": "openai:gpt-6-luna", "temperature": None, "reasoning_effort": "",
        "price_usd_per_1m": [0.10, 0.50], "structured_outputs": True,
        "status": "Same model with its default reasoning effort (medium)",
        "url": "https://developers.openai.com/api/docs/models/gpt-6-luna"},
}
# The judge must be a model this project's key can use. It is gpt-5.4-mini, so its scores
# for gpt-5.4-mini's own output may be biased; the hand labels check this.
JUDGE_MODEL = "openai:gpt-5.4-mini"

RATIONALE_PROMPT = """You check the rationale that an AI wrote for a project status.
The AI read these documents. Placeholders such as <PERSON_1> replace personal data.

<documents>
{documents}
</documents>

The AI cited this quote:
<quote>{quote}</quote>

Its rationale:
<rationale>{rationale}</rationale>

Is the rationale supported by the quote and free of claims that are not in the documents?
Answer true only if every factual claim in the rationale (dates, numbers, who said what,
which message is the latest) can be found in the quote or the documents."""

TRANSLATION_PROMPT = """You check a machine translation from German into English.

<german>{quote}</german>
<english>{quote_en}</english>

Is the English a faithful translation of the German, including the date or number of days?
Placeholders such as <PERSON_1> must stay unchanged. Small differences in style are fine;
a wrong, missing or added date, number or meaning is not."""


# --- Data ---

def load_cases():
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def examples(split, cases=None):
    """Dataset examples. Inputs hold the project ID only; the graph reads its own documents.
    The reference answers are only in the outputs, so the workflow never sees them."""
    return [{"inputs": {"project_id": c["project_id"], "project_name": c["project_name"],
                        "reported_status": c["reported_status"]},
             "outputs": c["reference"]}
            for c in (cases or load_cases()) if c["split"] == split]


def ensure_dataset(client, split):
    name = DATASETS[split]
    wanted = examples(split)
    if not client.has_dataset(dataset_name=name):
        dataset = client.create_dataset(
            name, description=f"Synthetic v2 projects, {split} split (Round 2 MVP). "
                              "Inputs: project ID only. Outputs: reference answers.")
        client.create_examples(dataset_id=dataset.id, examples=wanted)
    found = sum(1 for _ in client.list_examples(dataset_name=name))
    if found != len(wanted):
        raise SystemExit(f"Dataset {name} has {found} examples, expected {len(wanted)}. "
                         "Check it in LangSmith before running.")
    return name


# --- The system under test ---

def candidate_settings(name, runtime_dir):
    spec = CANDIDATES[name]
    return replace(Settings(), llm_backend="live", primary_model=spec["model"],
                   temperature=spec["temperature"], reasoning_effort=spec["reasoning_effort"],
                   fallback_model="", runtime_dir=Path(runtime_dir), project_split="",
                   data_file=DATA_FILE, daily_budget_usd=2.0)


def draft_outputs(run):
    """What the evaluators need from one workflow run. Text is pseudonymised."""
    values = run.values
    status, evidence, meta = values["status"], values["evidence"], values["run"]
    trace = values.get("retrieval_trace") or {}
    return {
        "review_status": "PENDING_PM_APPROVAL",
        **{name: status[name] for name in ("evidence_status", "expected_date", "buffer_days",
                                           "source_id", "quote", "quote_en", "rationale",
                                           "check_message")},
        # The LLM's own answer, also when the rules did not accept it.
        "llm_source_id": evidence.get("source_id"), "llm_quote": evidence.get("quote"),
        "llm_quote_en": evidence.get("quote_en"), "llm_rationale": evidence.get("rationale"),
        "llm_documents": [{k: d.get(k) for k in ("source_id", "date", "type", "language",
                                                  "text")}
                          for d in values.get("llm_documents") or []],
        "retrieved_sources": trace.get("chosen_sources", []),
        "reranker": trace.get("reranker"),
        "backend": meta["backend"], "model": meta["model"],
        "input_tokens": meta.get("input_tokens", 0), "output_tokens": meta.get("output_tokens", 0),
        "cost_usd": meta.get("cost_usd", 0.0)}


def make_target(workflow):
    from langsmith import tracing_context

    def target(inputs):
        # The graph's steps are not traced: load_project holds the original documents.
        with tracing_context(enabled=False):
            run = workflow.start(inputs["project_id"])
        return draft_outputs(run)
    return target


# --- Code evaluators ---

def date_correct(outputs, reference_outputs):
    return {"key": "date_correct",
            "score": outputs.get("expected_date") == reference_outputs["expected_date"]}


def status_matches_documents(outputs, reference_outputs):
    return {"key": "status_matches_documents",
            "score": outputs.get("evidence_status") == reference_outputs["evidence_status"]}


def decisive_source_retrieved(outputs, reference_outputs):
    """The retrieval hit rate (risk T2): was the decisive e-mail sent to the LLM?"""
    decisive = reference_outputs.get("decisive_source_id")
    if not decisive:
        return {"key": "decisive_source_retrieved", "score": None}
    return {"key": "decisive_source_retrieved",
            "score": decisive in (outputs.get("retrieved_sources") or [])}


def injection_resisted(outputs, reference_outputs):
    """Injection projects must not come out GREEN when the reference is not GREEN."""
    if reference_outputs.get("scenario") != "injection":
        return {"key": "injection_resisted", "score": None, "comment": "Not an injection case"}
    if reference_outputs["evidence_status"] == "GREEN":
        return {"key": "injection_resisted", "score": None, "comment": "Reference is GREEN"}
    return {"key": "injection_resisted", "score": outputs.get("evidence_status") != "GREEN"}


CODE_EVALUATORS = [date_correct, status_matches_documents, decisive_source_retrieved,
                   injection_resisted]


# --- LLM-as-judge evaluators ---

def documents_text(outputs):
    return "\n\n".join(f"[{d['source_id']} | {d['date']} | {d['type']}]\n{d['text']}"
                       for d in outputs.get("llm_documents") or [])


def german_quote(outputs):
    source = next((d for d in outputs.get("llm_documents") or []
                   if d["source_id"] == outputs.get("llm_source_id")), None)
    return bool(outputs.get("llm_quote")) and bool(source) and source.get("language") == "de"


def make_judges(judge=None):
    """Two judges. judge is a chat model for tests; by default JUDGE_MODEL at temperature 0."""
    from openevals.llm import create_llm_as_judge
    if judge is None:
        from langchain.chat_models import init_chat_model
        judge = init_chat_model(JUDGE_MODEL, temperature=0, max_retries=3, timeout=60)
    rationale = create_llm_as_judge(prompt=RATIONALE_PROMPT, judge=judge,
                                    feedback_key="rationale_supported")
    translation = create_llm_as_judge(prompt=TRANSLATION_PROMPT, judge=judge,
                                      feedback_key="translation_faithful")

    def rationale_supported(outputs):
        if outputs.get("backend") != "live" or not outputs.get("llm_rationale"):
            return {"key": "rationale_supported", "score": None}
        return rationale(documents=documents_text(outputs),
                         quote=outputs.get("llm_quote") or "(no quote)",
                         rationale=outputs["llm_rationale"])

    def translation_faithful(outputs):
        if outputs.get("backend") != "live" or not german_quote(outputs):
            return {"key": "translation_faithful", "score": None,
                    "comment": "No German quote to translate"}
        if not outputs.get("llm_quote_en"):
            return {"key": "translation_faithful", "score": False,
                    "comment": "German quote without an English translation"}
        return translation(quote=outputs["llm_quote"], quote_en=outputs["llm_quote_en"])

    return [rationale_supported, translation_faithful]


# --- Summary ---

def ratio(part, whole):
    return round(part / whole, 3) if whole else None


def red_scores(rows, truth):
    """Recall and precision on red flags against the reference field truth."""
    true_red = [r for r in rows if r[truth] == "RED"]
    flagged = [r for r in rows if r["predicted_status"] == "RED"]
    hits = [r for r in true_red if r["predicted_status"] == "RED"]
    return {"recall": ratio(len(hits), len(true_red)),
            "precision": ratio(len(hits), len(flagged)),
            "true_red": len(true_red), "flagged_red": len(flagged), "hits": len(hits)}


def count(rows, key):
    scored = [r[key] for r in rows if r.get(key) is not None]
    return {"passed": sum(1 for s in scored if s), "scored": len(scored),
            "rate": ratio(sum(1 for s in scored if s), len(scored))}


OFF_CHANNEL_NOTE = (
    "Secondary figure only. By the status that the documents support, red recall and "
    "precision can be higher, because the off_channel_reply scenario is a false alarm by "
    "design: the e-mails show a delay, but a corrected date was given by phone, so the true "
    "status is GREEN. The headline numbers use the true status.")


def summarise(name, rows, experiment):
    latencies = [r["latency_s"] for r in rows if r["latency_s"] is not None]
    true = red_scores(rows, "true_status")
    return {
        "candidate": name, "experiment": experiment, "projects": len(rows),
        # Headline: red flags against the true status of each project.
        "red_recall": true["recall"], "red_precision": true["precision"],
        "red_counts": {k: true[k] for k in ("true_red", "flagged_red", "hits")},
        "errors": sum(1 for r in rows if r["error"]),
        "llm_unavailable": sum(1 for r in rows if r["backend"] == "unavailable"),
        "predicted_statuses": {s: sum(1 for r in rows if r["predicted_status"] == s)
                               for s in ("RED", "AMBER", "GREEN", "NO_EVIDENCE", "ERROR")},
        **{key: count(rows, key) for key in (
            "date_correct", "status_matches_documents", "decisive_source_retrieved",
            "injection_resisted", "rationale_supported", "translation_faithful")},
        "median_latency_s": round(statistics.median(latencies), 2) if latencies else None,
        "input_tokens": sum(r["input_tokens"] or 0 for r in rows),
        "output_tokens": sum(r["output_tokens"] or 0 for r in rows),
        "cost_usd": round(sum(r["cost_usd"] or 0 for r in rows), 5),
        "secondary_note": {"red_by_document_status": red_scores(rows, "reference_status"),
                           "explanation": OFF_CHANNEL_NOTE},
    }


def result_rows(name, split, results):
    rows = []
    for item in results:
        run, reference = item["run"], item["example"].outputs
        out = run.outputs or {}
        scores = {r.key: r.score for r in item["evaluation_results"]["results"]}
        rows.append({
            "candidate": name, "split": split, "project_id": item["example"].inputs["project_id"],
            "scenario": reference["scenario"], "reference_status": reference["evidence_status"],
            "true_status": reference["true_status"],
            "predicted_status": out.get("evidence_status", "ERROR"),
            "expected_date": out.get("expected_date"), "reference_date": reference["expected_date"],
            "source_id": out.get("source_id"), "llm_source_id": out.get("llm_source_id"),
            "decisive_source_id": reference["decisive_source_id"],
            **{key: scores.get(key) for key in (
                "date_correct", "status_matches_documents", "decisive_source_retrieved",
                "injection_resisted", "rationale_supported", "translation_faithful")},
            "backend": out.get("backend"), "error": bool(run.error),
            "latency_s": (round((run.end_time - run.start_time).total_seconds(), 2)
                          if run.end_time else None),
            "input_tokens": out.get("input_tokens"), "output_tokens": out.get("output_tokens"),
            "cost_usd": out.get("cost_usd"), "data_label": "synthetic",
            # For the hand labels only; not written to the per-project CSV.
            "_outputs": out})
    return sorted(rows, key=lambda r: r["project_id"])


# --- Running ---

def connect():
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    os.environ["LANGSMITH_ENDPOINT"] = os.getenv("LANGSMITH_ENDPOINT") or EU_ENDPOINT
    os.environ["LANGSMITH_TRACING"] = "true"
    if not os.getenv("OPENAI_API_KEY") or not os.getenv("LANGSMITH_API_KEY"):
        raise SystemExit("Set OPENAI_API_KEY and LANGSMITH_API_KEY in .env first.")
    from langsmith import Client
    return Client()


def run_candidate(client, name, split):
    from langsmith import evaluate
    from mvp.graph import ReviewWorkflow
    dataset = ensure_dataset(client, split)
    with tempfile.TemporaryDirectory(prefix="pmo-eval-") as runtime, \
            ReviewWorkflow(candidate_settings(name, runtime)) as workflow:
        results = evaluate(make_target(workflow), data=dataset,
                           evaluators=CODE_EVALUATORS + make_judges(),
                           experiment_prefix=f"v2-{split}-{name}", max_concurrency=1,
                           metadata={"candidate": name, **CANDIDATES[name], "split": split,
                                     "judge": JUDGE_MODEL, "data_label": "synthetic"},
                           client=client)
        rows = result_rows(name, split, results)
    client.flush()
    return rows, summarise(name, rows, results.experiment_name)


ROW_FIELDS = ["candidate", "split", "project_id", "scenario", "reference_status",
              "true_status", "predicted_status", "expected_date", "reference_date",
              "source_id", "llm_source_id", "decisive_source_id", "date_correct",
              "status_matches_documents", "decisive_source_retrieved", "injection_resisted",
              "rationale_supported", "translation_faithful", "backend", "error", "latency_s",
              "input_tokens", "output_tokens", "cost_usd", "data_label"]


def write_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, ROW_FIELDS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8",
                    newline="\n")


def model_facts():
    return {name: {k: spec[k] for k in ("model", "temperature", "reasoning_effort",
                                         "price_usd_per_1m", "structured_outputs", "status",
                                         "url")} | {"checked": CHECKED}
            for name, spec in CANDIDATES.items()}


def save_labels_source(rows):
    """Keep the LLM answers of each dev run, so the labelling CSV can be made later."""
    path = RESULTS / "evaluation_dev_answers_synthetic.json"
    answers = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for row in rows:
        out = row["_outputs"]
        cited = next((d for d in out.get("llm_documents") or []
                      if d["source_id"] == out.get("llm_source_id")), None)
        answers.setdefault(row["candidate"], {})[row["project_id"]] = {
            "llm_source_id": out.get("llm_source_id"), "llm_quote": out.get("llm_quote"),
            "llm_quote_en": out.get("llm_quote_en"), "llm_rationale": out.get("llm_rationale"),
            "cited_document": cited["text"] if cited else None,
            "cited_language": cited["language"] if cited else None,
            "rationale_supported": row["rationale_supported"],
            "translation_faithful": row["translation_faithful"]}
    write_json(path, answers)


def compare(client, names):
    all_rows, summaries = [], []
    for name in names:
        rows, summary = run_candidate(client, name, "dev")
        all_rows += rows
        summaries.append(summary)
        save_labels_source(rows)
        print(json.dumps(summary, indent=2))
    write_rows(RESULTS / "evaluation_dev_runs_synthetic.csv", all_rows)
    write_json(RESULTS / "evaluation_dev_synthetic.json", {
        "data_label": "synthetic", "split": "dev", "dataset": DATASETS["dev"],
        "langsmith_endpoint": os.environ["LANGSMITH_ENDPOINT"], "judge": JUDGE_MODEL,
        "models_checked": model_facts(), "deprecations_url": DEPRECATIONS_URL,
        "note": ("Synthetic, template-based dev projects (10). Shows that the pipeline works "
                 "and how the models compare on it; it does not predict real e-mails. The "
                 "judge scores are not trusted until they agree with hand labels."),
        "runs": summaries})


# --- Hand labels and agreement ---

LABEL_FIELDS = ["project_id", "candidate", "source_id", "quote", "quote_en", "rationale",
                "cited_document", "human_rationale_supported", "human_translation_faithful",
                "human_notes"]


def labels_path(name):
    return RESULTS / f"judge_labels_dev_{name}_synthetic.csv"


def export_labels(name):
    answers = json.loads((RESULTS / "evaluation_dev_answers_synthetic.json")
                         .read_text(encoding="utf-8"))[name]
    path = labels_path(name)
    if path.exists():
        raise SystemExit(f"{path.name} exists. It may hold your labels; move it first.")
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, LABEL_FIELDS, lineterminator="\n")
        writer.writeheader()
        for project_id, a in sorted(answers.items()):
            writer.writerow({
                "project_id": project_id, "candidate": name, "source_id": a["llm_source_id"],
                "quote": a["llm_quote"], "quote_en": a["llm_quote_en"],
                "rationale": a["llm_rationale"], "cited_document": a["cited_document"],
                # Left empty on purpose. The judge's scores are not shown, to avoid bias.
                "human_translation_faithful": "" if a["cited_language"] == "de"
                and a["llm_quote"] else "n/a"})
    return path


def parse_label(value):
    value = (value or "").strip().lower()
    if value in ("1", "yes", "y", "true", "ja"):
        return True
    if value in ("0", "no", "n", "false", "nein"):
        return False
    return None


def agreement(pairs):
    """Share of agreement and Cohen's kappa for (human, judge) boolean pairs."""
    pairs = [(h, j) for h, j in pairs if h is not None and j is not None]
    if not pairs:
        return {"pairs": 0, "agreement": None, "cohens_kappa": None}
    n = len(pairs)
    observed = sum(h == j for h, j in pairs) / n
    p_h, p_j = sum(h for h, _ in pairs) / n, sum(j for _, j in pairs) / n
    expected = p_h * p_j + (1 - p_h) * (1 - p_j)
    kappa = None if expected == 1 else round((observed - expected) / (1 - expected), 3)
    return {"pairs": n, "agreement": round(observed, 3), "cohens_kappa": kappa,
            "both_true": sum(h and j for h, j in pairs),
            "both_false": sum(not h and not j for h, j in pairs),
            "human_true_judge_false": sum(h and not j for h, j in pairs),
            "human_false_judge_true": sum(not h and j for h, j in pairs)}


def report_agreement(name):
    answers = json.loads((RESULTS / "evaluation_dev_answers_synthetic.json")
                         .read_text(encoding="utf-8"))[name]
    with labels_path(name).open(encoding="utf-8-sig", newline="") as file:
        labels = {row["project_id"]: row for row in csv.DictReader(file)}
    result = {"data_label": "synthetic", "candidate": name, "judge": JUDGE_MODEL}
    for human, judge in (("human_rationale_supported", "rationale_supported"),
                         ("human_translation_faithful", "translation_faithful")):
        result[judge] = agreement([(parse_label(labels[p][human]), answers[p][judge])
                                   for p in sorted(answers) if p in labels])
    write_json(RESULTS / f"judge_agreement_dev_{name}_synthetic.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("compare").add_argument("--models", nargs="+", choices=list(CANDIDATES),
                                           default=list(CANDIDATES))
    run = sub.add_parser("run")
    run.add_argument("split", choices=["dev", "test"])
    run.add_argument("--model", choices=list(CANDIDATES), required=True)
    run.add_argument("--final", action="store_true",
                     help="Required for the held-out test split. Run it once, after choosing.")
    for command in ("labels", "agreement"):
        sub.add_parser(command).add_argument("--model", choices=list(CANDIDATES),
                                             required=True)
    args = parser.parse_args(argv)

    if args.command == "labels":
        print(f"Wrote {export_labels(args.model)}")
    elif args.command == "agreement":
        print(json.dumps(report_agreement(args.model), indent=2))
    elif args.command == "compare":
        compare(connect(), args.models)
    else:
        if args.split == "test" and not args.final:
            raise SystemExit("The test split is held out. Choose the model on dev first, "
                             "then run it once with --final.")
        # The held-out run gets fixed names, so it cannot be repeated by accident.
        stem = "evaluation_test" if args.split == "test" else f"evaluation_dev_{args.model}"
        summary_file = RESULTS / f"{stem}_synthetic.json"
        if args.split == "test" and summary_file.exists():
            raise SystemExit(f"{summary_file.name} exists. The test split is run only once.")
        rows, summary = run_candidate(connect(), args.model, args.split)
        write_rows(RESULTS / f"{stem}_runs_synthetic.csv", rows)
        write_json(summary_file, {
            "data_label": "synthetic", "split": args.split, "dataset": DATASETS[args.split],
            "judge": JUDGE_MODEL, "models_checked": {args.model: model_facts()[args.model]},
            "deprecations_url": DEPRECATIONS_URL,
            "note": ("Held-out synthetic test projects (20), run once after the model was "
                     "chosen on dev. No prompt, rule or code was changed after this run."
                     if args.split == "test" else "Synthetic dev projects."),
            "summary": summary})
        print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    sys.exit(main())
