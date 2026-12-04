# Round 1 proof of concept (n8n)

**What it does.** Once a week (or when started manually), the n8n workflow reads the **synthetic** project documents from this repository and sends each dev project to an LLM. The AI step returns a commissioning date or number of days, the source ID, an exact quote and a short rationale in a fixed JSON format. A code node, without AI, checks that the quote is in the cited document, calculates the buffer to the deadline and sets RED, AMBER, GREEN or `NO_EVIDENCE`. The output is a drafted alert or status for the project manager, marked `PENDING_PM_APPROVAL`; nothing is sent. Node details: [workflow documentation](workflow_documentation.md).

**Tools and why.** n8n shows the whole use case end to end without writing an application ([decision log](../docs/DECISIONS.md), 2026-11-29). `gpt-4o-mini` returns the fixed JSON format at low cost; its API key sits in an n8n credential, not in the workflow file. The Round 1 LangSmith evaluation (`langsmith/`) measured the same extraction step separately.

**AI capability shown.** The AI finds the decisive date in a letter and quotes it, while code keeps the colour reproducible. A failed AI call gives `NO_EVIDENCE`, never a colour.

**Limits compared with production.** Synthetic, template-based documents only; no human approval is recorded; no decision log; no personal data redaction; all documents of a project go to the model, without retrieval; the deprecated `gpt-4o-mini` is still used; no German letters in the Round 1 data; it runs on demand, not as a monitored service.

**How to reproduce.** Follow [Run the workflow](workflow_documentation.md#run-the-workflow). The [screenshots](workflow_documentation.md#screenshots) show a normal run and a run with a failed AI call.

**From POC to MVP.** The MVP replaces the linear n8n flow with a LangGraph workflow that stops for a project manager's approval, adds retrieval with a reranker, Presidio redaction, stricter evidence rules and a decision log, and is evaluated on a held-out synthetic set ([MVP documentation](../mvp/mvp_documentation.md)).

**Demo.** No demo recording of the POC is required for this cohort. The demo recording is of the MVP (step 13).
