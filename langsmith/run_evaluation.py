"""Run the evidence extraction on synthetic projects, trace it in LangSmith and score it.

Usage: python langsmith/run_evaluation.py [dev|test]
"""
import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
os.environ["LANGSMITH_ENDPOINT"] = (os.getenv("LANGSMITH_ENDPOINT")
                                    or "https://eu.api.smith.langchain.com")
os.environ["LANGSMITH_TRACING"] = "true"

from langsmith import Client, evaluate, traceable  # noqa: E402
from langsmith.wrappers import wrap_openai  # noqa: E402

CONFIG = json.loads((ROOT / "langsmith/extraction_config.json").read_text(encoding="utf-8"))
CASES = json.loads((ROOT / "data/project_documents_synthetic.json").read_text(encoding="utf-8"))
RED_BELOW, AMBER_BELOW = 30, 90  # estimates, same as in the n8n workflow


def norm(text):
    return re.sub(r"\s+", " ", text or "").strip()


@traceable(name="Check evidence and set status")
def apply_rules(project, e):
    """Set the status with the same rules as the n8n workflow. No AI is used here."""
    expected, problem = None, None
    if e["evidence_type"] == "none":
        problem = "No commissioning date in the evidence"
    else:
        doc = next((d for d in project["documents"] if d["source_id"] == e["source_id"]), None)
        quote = norm(e["quote"])
        if not doc or not quote or quote not in norm(doc["text"]):
            problem = "Quote not found in the cited source"
        elif e["evidence_type"] == "explicit_date":
            try:
                day = date.fromisoformat(e["commissioning_date"] or "")
            except ValueError:
                day = None
            if day and re.search(rf"(^|\D){day.day} {day:%B %Y}(\D|$)", quote):
                expected = day
            else:
                problem = "Date not found in the quote"
        elif (e["offset_days"] is not None
              and re.search(rf"(^|\D){e['offset_days']} days", quote)):
            expected = (date.fromisoformat(project["planned_commissioning_date"])
                        + timedelta(days=e["offset_days"]))
        else:
            problem = "Number of days not found in the quote"
    buffer = (date.fromisoformat(project["deadline"]) - expected).days if expected else None
    status = ("NO_EVIDENCE" if buffer is None else "RED" if buffer < RED_BELOW
              else "AMBER" if buffer < AMBER_BELOW else "GREEN")
    return {"evidence_status": status, "buffer_days": buffer,
            "expected_date": expected.isoformat() if expected else None,
            "source_id": None if problem else e["source_id"],
            "quote": None if problem else e["quote"], "rationale": problem or e["rationale"],
            "approval_status": "PENDING_PM_APPROVAL"}


def main():
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"
    if split not in ("dev", "test"):
        sys.exit("Use 'dev' or 'test'.")
    if not os.getenv("OPENAI_API_KEY") or not os.getenv("LANGSMITH_API_KEY"):
        sys.exit("Set OPENAI_API_KEY and LANGSMITH_API_KEY in .env first.")
    llm, client = wrap_openai(OpenAI(max_retries=3, timeout=60)), Client()

    name = f"evidence-based-pmo-synthetic-{split}"
    if not client.has_dataset(dataset_name=name):
        dataset = client.create_dataset(name, description="Synthetic project documents")
        client.create_examples(dataset_id=dataset.id, examples=[
            {"inputs": {k: v for k, v in c.items() if k not in ("reference", "split")},
             "outputs": c["reference"]} for c in CASES if c["split"] == split])

    def assess(inputs):
        response = llm.chat.completions.create(
            model=CONFIG["model"], temperature=0,
            messages=[{"role": "system", "content": CONFIG["system_prompt"]},
                      {"role": "user", "content": json.dumps({
                          "planned_commissioning_date": inputs["planned_commissioning_date"],
                          "documents": inputs["documents"]})}],
            response_format={"type": "json_schema", "json_schema": {
                "name": "commissioning_evidence", "strict": True, "schema": CONFIG["schema"]}})
        result = apply_rules(inputs, json.loads(response.choices[0].message.content))
        return {**result, "input_tokens": response.usage.prompt_tokens,
                "output_tokens": response.usage.completion_tokens}

    def date_correct(outputs, reference_outputs):
        return outputs.get("expected_date") == reference_outputs["expected_date"]

    def status_matches_documents(outputs, reference_outputs):
        return outputs.get("evidence_status") == reference_outputs["evidence_status"]

    results = evaluate(assess, data=name, evaluators=[date_correct, status_matches_documents],
                       experiment_prefix=f"{split}-{CONFIG['model']}", max_concurrency=4,
                       client=client)
    rows = []
    for item in results:
        run, ref, out = item["run"], item["example"].outputs, item["run"].outputs or {}
        inputs = item["example"].inputs
        rows.append({
            "project_id": inputs["project_id"], "split": split,
            "scenario": ref["scenario"], "reported_status": inputs["reported_status"],
            "predicted_status": out.get("evidence_status", "ERROR"),
            "evidence_status": ref["evidence_status"], "true_status": ref["true_status"],
            "date_correct": out.get("expected_date") == ref["expected_date"] and not run.error,
            "latency_s": round((run.end_time - run.start_time).total_seconds(), 2),
            "input_tokens": out.get("input_tokens"), "output_tokens": out.get("output_tokens"),
            "data_label": "synthetic"})
    client.flush()
    df = pd.DataFrame(rows).sort_values("project_id")
    df.to_csv(ROOT / f"langsmith/results_{split}_synthetic.csv", index=False)

    flagged, red = df.predicted_status == "RED", df.true_status == "RED"
    hits = int((flagged & red).sum())
    summary = {
        "data_label": "synthetic", "split": split, "model": CONFIG["model"],
        "experiment": results.experiment_name, "projects": len(df),
        "red_recall": round(hits / int(red.sum()), 3), "true_red_found": hits,
        "true_red_total": int(red.sum()),
        "red_precision": round(hits / int(flagged.sum()), 3) if flagged.any() else None,
        "red_flags_raised": int(flagged.sum()),
        "status_matches_documents": int((df.predicted_status == df.evidence_status).sum()),
        "dates_correct": int(df.date_correct.sum()),
        "median_latency_s": float(df.latency_s.median()),
        "mean_input_tokens": round(float(df.input_tokens.mean()), 1),
        "mean_output_tokens": round(float(df.output_tokens.mean()), 1)}
    (ROOT / f"langsmith/summary_{split}_synthetic.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(df.drop(columns="data_label").to_string(index=False))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
