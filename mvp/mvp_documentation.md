# Evidence-Based PMO: MVP documentation

**Data label:** all projects, documents, people and results in this MVP are **synthetic**. The MaStR extract on the Tableau dashboard is the only real (public) data in the repository, and the MVP does not use it.

## What it does

The MVP reads each project's reports and grid operator e-mails and drafts a red, amber or green status, with the exact sentence and e-mail it is based on. Fixed rules, not the AI, decide the colour, and if the evidence cannot be checked the answer is "no evidence" instead of a guess. A project manager must approve or reject every draft before it reaches the CEO report, and every decision is logged.

## Architecture

```mermaid
flowchart TD
    subgraph Inputs
        D["Synthetic project documents<br/>data/project_documents_v2_synthetic.json"]
        U["Check a new letter page<br/>pasted or uploaded letter"]
        A["Local API<br/>POST /assess (project ID)"]
    end
    D --> L["load_project<br/>original text, never saved"]
    U --> L
    A --> L
    L --> P["redact_pii<br/>Presidio: names, e-mails, phones, IBANs → placeholders"]
    P --> R["retrieve<br/>Chroma + local multilingual embeddings,<br/>filter: grid operator e-mails, cross-encoder rerank"]
    R --> X["extract (LLM)<br/>gpt-6-luna, fallback gpt-5.4-mini:<br/>date, quote, translation, rationale"]
    X --> C["check_and_score (rules, no AI)<br/>quote exists word for word? newer e-mail?<br/>buffer to deadline → RED / AMBER / GREEN / NO_EVIDENCE"]
    P -. "all redacted documents" .-> C
    C --> H{{"human_review<br/>STOP: a project manager approves or rejects"}}
    H --> S[("record_decision<br/>SQLite decision log + CSV export")]
    S --> CEO["CEO report<br/>approved statuses only"]
```

- **LLM vs rules.** The LLM only proposes a date or an offset, with a quote. `mvp/rules.py` checks the quote against the redacted document, sets the colour and returns `NO_EVIDENCE` if any check fails.
- **The stop.** LangGraph's `interrupt` pauses every run at `human_review`. The checkpoint is saved in SQLite, so an open review survives a restart.
- **Presidio and retrieval.** Both run locally, before anything is sent to OpenAI. The LLM sees at most 4 redacted documents. The rules always check all redacted documents, so a newer e-mail that retrieval missed still blocks an old date.

Code: `mvp/graph.py` (workflow), `mvp/pii.py`, `mvp/retrieval.py`, `mvp/llm.py`, `mvp/rules.py`, `mvp/store.py` (decision log), `mvp/app.py` and `mvp/app_pages/` (Streamlit), `mvp/api.py` (FastAPI), `mvp/mcp_server.py` (read-only MCP server), `mvp/letters.py` (new letters), `mvp/evaluate.py` (LangSmith evaluation).

## Which technology does which job, and why

| Technology | Job in the MVP | Why this one |
|---|---|---|
| LangGraph | The workflow as a state machine with a human approval stop and SQLite checkpoints | The `interrupt` stop and durable checkpoints make "a person decides" part of the workflow, not a UI convention. The original documents are kept in an untracked channel, so they are never saved. |
| Streamlit | The review app: portfolio, project review, check a new letter, CEO report, decision log, About | Fast to build for a PMO audience; runs on the local machine only. |
| RAG with a reranker | Chroma in memory, local multilingual embeddings (`paraphrase-multilingual-MiniLM-L12-v2`), local multilingual cross-encoder (`mmarco-mMiniLMv2-L12-H384-v1`) | Grid operator letters are German. The multilingual model found the decisive e-mail far more often than the English one when no filter was used (see Measured results). Everything runs locally, so document text is not sent out for indexing. |
| Presidio | Replaces names, e-mail addresses, phone numbers and IBANs with placeholders before the LLM call (spaCy `en_core_web_md` and `de_core_news_md`) | Names are not needed for a project status. Dates and organisation names are kept, because the rules need them. |
| OpenAI `gpt-6-luna` (primary, reasoning effort `none`) and `gpt-5.4-mini` (fallback) | Extract date, quote, English translation and rationale as structured output | On the synthetic dev split all candidates scored the same; `gpt-6-luna` was the cheapest, is not deprecated, and is OpenAI's listed replacement for `gpt-4o-mini` (shutdown 2027-01-14). See `docs/DECISIONS.md`. |
| LangSmith | Evaluation of the whole workflow on synthetic datasets, with code evaluators and an LLM judge (`gpt-5.4-mini`) | Repeatable experiments with latency, tokens and cost. Only evaluation runs on synthetic data are traced; the app and API keep tracing off. |
| FastAPI | Local API: `POST /assess`, `GET /decisions`, `GET /health` | Lets another local tool, such as n8n, request drafts. It cannot approve. |
| MCP Python SDK (`mcp` 2.3.0, `MCPServer`, formerly FastMCP) | Read-only MCP server with two tools: `get_portfolio_status` and `get_project_evidence` | Lets an MCP client such as Claude Desktop answer questions about approved statuses, with their sources. It has no tool that can change, approve or reject a status. |
| SQLite | Decision log and workflow checkpoints | No server needed for an MVP; the log refuses invalid decisions at database level. |

## Install and run from a fresh clone

Tested on Windows 10 with **Python 3.14.3**. Other operating systems should work but were not tested.

```bash
git clone https://github.com/s-rostovskyi/evidence-based-pmo.git
cd evidence-based-pmo
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

The install includes PyTorch for the local models and took 8.2 minutes in a fresh-clone check on 2026-12-03 (the time depends on the connection).

Install the two spaCy models in the exact versions used (3.8.0, for spaCy 3.8):

```bash
python -m spacy download en_core_web_md-3.8.0 --direct
python -m spacy download de_core_news_md-3.8.0 --direct
```

Copy `.env.example` to `.env`. All values may stay empty for offline mode; for live mode, add `OPENAI_API_KEY`.

**First start: local models.** The retrieval models download from Hugging Face on first use: the multilingual embedding model (458 MB) and the multilingual cross-encoder (470 MB), about 0.9 GB in total. Two English comparison models add Chroma's default embedding model (166 MB on disk, needed by the tests) and an English cross-encoder (88 MB, used only by `mvp/eval_retrieval.py`). The spaCy models are about 54 MB (English) and 60 MB (German) on disk. Sizes were measured in the local model caches on 2026-12-03. Download time depends on the connection: about 3 minutes at 50 Mbit/s (estimate). Load them once before running the tests, because the tests run offline:

```bash
python -c "from mvp import retrieval; retrieval.embedding_function('multilingual'); retrieval.embedding_function('english'); retrieval._cross_encoder('cross-encoder')"
```

Then, from the repository root:

| What | Command |
|---|---|
| Review app | `streamlit run mvp/app.py` (opens <http://localhost:8501>; the first start can take about a minute) |
| Local API | `uvicorn mvp.api:app --host 127.0.0.1 --port 8000` (docs at <http://127.0.0.1:8000/docs>) |
| MCP server | `python -m mvp.mcp_server` (stdio; normally started by an MCP client, see [MCP server](#mcp-server-read-only)) |
| Tests | `python -m pytest mvp/tests` (about 4 minutes; no network, no key) |
| Retrieval check | `python -m mvp.eval_retrieval` (also downloads the English cross-encoder on first use) |
| Redaction check | `python -m mvp.eval_pii` |
| LangSmith evaluation | `python -m mvp.evaluate compare` (dev split; needs `OPENAI_API_KEY` and `LANGSMITH_API_KEY`; costs a few US cents) |

The app has one dark theme ("Slate", cobalt accent, Inter and Roboto Mono, set in `mvp/.streamlit/config.toml`); there is no light mode and no theme switcher. `STREAMLIT_*` environment variables and command-line flags override `mvp/.streamlit/config.toml`. Keep `server.address = "localhost"`: the app has no sign-in.

Demo recording: [demo/mvp_demo_synthetic.mp4](demo/mvp_demo_synthetic.mp4) (3:16, synthetic data, no sound, English captions burned in and in [demo/mvp_demo_synthetic.srt](demo/mvp_demo_synthetic.srt)); the presenter narrates live, and the scenes are listed in [demo/README.md](demo/README.md).

## Run without an API key (offline mode)

Set `PMO_LLM_BACKEND=offline` in `.env` (or in the shell) and start the app. Without this setting the app runs in live mode, and without a key every draft becomes `NO_EVIDENCE` with "LLM unavailable".

In offline mode, simple text patterns replace the LLM. Everything else is the real MVP: redaction, retrieval, the rules, the review stop, comment rules, the decision log, the CEO report, the new-letter page and the API. A grader can click through the whole flow:

1. **Portfolio** → **Assess portfolio** creates a draft for each project.
2. **Project review** → choose a project (or select **Open evidence** under the portfolio table), read the quote and source on the left, then approve or reject on the right, under the reported and evidence status. Rejecting, or approving a RED status, needs a comment. If the grid operator gives a provisional date that is already after the deadline, the draft stays `NO_EVIDENCE`, and the left column shows the letter with the date sentence and the qualifying sentence highlighted, the provisional date and how many days after the deadline it is (sample: `letter_aster_provisional_synthetic_de.txt`, Project Aster, 57 days). This view is for the reviewer only; the evidence fields, the decision log, the API, the MCP server and the CEO report do not change.
3. **CEO report** shows only approved statuses. It opens with the coverage ("Approved current status: X of N projects", then how many wait for approval, were rejected or are not assessed) and says that the tiles count approved statuses only; the Markdown download starts with the same line. **Decision log** lists every decision.
4. **Check a new letter** → choose Project Aster and paste `mvp/samples/letter_aster_delay_synthetic_de.txt`; the draft opens on the review page as RED. Other samples: `letter_aster_no_date_synthetic_de.txt` (Project Aster, `NO_EVIDENCE`: no date yet) and `sample_letter_cancelled_date_synthetic.txt` (Project Jasmine, `NO_EVIDENCE`: one sentence cancels a date and gives a new one). See `mvp/samples/README.md`.
5. **Portfolio** again → once a letter has been checked, the table has a **Letter check** column with the latest letter check per project (its status chip and approval state; a rejected check is the dashed chip), and the caption above the table names the projects whose current letter check differs from the current assessment. Letter checks never change the evidence status, the gap edge, the order of the rows, the KPI tiles or the CEO report. **Open evidence** lists the letter checks after the projects, with the same label as on Project review ("Project Aster (SYN2-01), uploaded letter UPLOAD-...").

The banner "Offline test mode: no AI model. Statuses come from text patterns; do not use them for decisions." is shown on every page under the title, and the CEO report download carries a warning. In live mode, a draft or an approved status that was made offline gets its own notice. Offline drafts have no English translation.

## MCP server (read-only)

`mvp/mcp_server.py` gives an MCP client read access to the decision log. It has exactly two tools:

| Tool | Returns |
|---|---|
| `get_portfolio_status()` | Each project with its reported status, its latest approved evidence status (date, buffer, source ID, model), `superseded_by_newer_run` and a `status_note`; projects without an approved status are listed separately |
| `get_project_evidence(project_id)` | The approved statuses of one project, newest first, each with source ID, quote (original language and unchecked English translation) and rationale, plus `superseded_by_newer_run` and `status_note` for the newest one |

Rules, the same as for the API and the Tableau export:

- Only **approved** decisions are read. Rejected drafts, open drafts and runs with an uploaded letter (run IDs with `:UPLOAD-`) are left out.
- No tool can change, approve or reject a status. The server uses only the read functions of `mvp/store.py`, opens the checkpoint database read-only to list run IDs (not the checkpoints themselves), does not call the LLM and does not create missing files. Both tools are marked read-only for the client.
- The output has no reviewer, comment or review times. Quotes and rationales come from the decision log, which stores them with placeholders such as `<PERSON_1>`.
- Every response carries `data_label: "synthetic"`, `ai_generated: true` and `model` (EU AI Act Art. 50(2)).
- "Latest approved" is not always the CEO report's current status: the CEO report hides an approved status once a newer run is pending or rejected. `superseded_by_newer_run` is then `true`, and `status_note` names the newer run. Rejected runs come from the decision log; pending runs are not in the decision log, so they are read as runs in the checkpoint database without a recorded decision, as in the review app. Uploaded letters do not count.

**Add it to Claude Desktop.** Open Settings → Developer → Edit config and add the server to `claude_desktop_config.json`. Replace `path/to/evidence-based-pmo` with the absolute path of your clone (Claude Desktop does not resolve relative paths). On macOS or Linux, the Python path is `.venv/bin/python`.

```json
{
  "mcpServers": {
    "evidence-based-pmo": {
      "command": "path/to/evidence-based-pmo/.venv/Scripts/python.exe",
      "args": ["-m", "mvp.mcp_server"],
      "env": {
        "PYTHONPATH": "path/to/evidence-based-pmo"
      }
    }
  }
}
```

Restart Claude Desktop. The server reads the decision log in `mvp/runtime/` by default; to read another runtime folder, add `"PMO_RUNTIME_DIR"` to `env`. It needs no API key. Tool answers are sent to the model provider of the MCP client, so use the server with synthetic data only; real project data would need a new data protection check first.

## Configuration

All variables are optional and live in `.env` (template: `.env.example`, values empty). Defaults are in `mvp/config.py`.

| Variable | Default | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | empty | Needed for live mode and the LangSmith evaluation |
| `LANGSMITH_API_KEY` | empty | Needed only for `mvp/evaluate.py` and `langsmith/run_evaluation.py` |
| `LANGSMITH_ENDPOINT` | EU endpoint (set by the evaluation scripts) | LangSmith region |
| `PMO_LLM_BACKEND` | `live` | `live` or `offline` (text patterns, no key needed) |
| `PMO_PRIMARY_MODEL` | `openai:gpt-6-luna` | Primary model |
| `PMO_TEMPERATURE` | not sent for the default model; `0` for others | `none` leaves the parameter out |
| `PMO_REASONING_EFFORT` | `none` for the default model; not sent for others | Reasoning effort of the primary model |
| `PMO_FALLBACK_MODEL` | `openai:gpt-5.4-mini` | Used when the primary model fails |
| `PMO_FALLBACK_TEMPERATURE` | `0` | Temperature of the fallback |
| `PMO_LLM_TIMEOUT_S` | `60` | Timeout per request in seconds |
| `PMO_DAILY_BUDGET_USD` | `1.0` | LLM spend per UTC day (estimate); kept in memory, a restart resets it |
| `PMO_EMBEDDING` | `multilingual` | `multilingual` or `english` |
| `PMO_RETRIEVAL_FILTER` | `grid operator correspondence` | Document type for retrieval, or `none` |
| `PMO_RERANKER` | `auto` | `auto` (Cohere if `COHERE_API_KEY` is set, else the local multilingual cross-encoder), `cohere`, `cross-encoder`, `cross-encoder-en` or `none` |
| `PMO_RETRIEVE_K` | `8` | Candidate chunks from the vector search |
| `PMO_RERANK_K` | `4` | Documents sent to the LLM |
| `COHERE_API_KEY` | empty | Optional; the `cohere` package is not in `requirements.txt` |
| `PMO_REDACT_PII` | `true` | Personal data redaction; keep it on |
| `PMO_PROJECT_SPLIT` | empty (all) | `dev` or `test` shows only that split |
| `PMO_RUNTIME_DIR` | `mvp/runtime` | Decision log, checkpoints and CSV export (ignored by Git) |
| `PMO_API_KEY` | empty | If set, the API requires it in the `X-API-Key` header (except `/health`) |

Status thresholds are fixed in code: RED below 30 days of buffer, AMBER below 90 (estimates, as in Round 1).

## Error handling

| Situation | What happens |
|---|---|
| Temporary LLM error (timeout, connection error, HTTP 408, 429 or 5xx) | Up to 3 attempts with exponential backoff (1 s, 2 s, … up to 8 s) and jitter. `insufficient_quota` is not retried. |
| A model fails 3 times in a row | Its circuit breaker opens for 60 s; requests go straight to the fallback model. |
| Primary model unavailable | The fallback model (`gpt-5.4-mini`) answers. |
| Daily budget used up | No further LLM requests that UTC day. |
| No model answers | The evidence is "LLM unavailable", the rules return `NO_EVIDENCE`, and the CEO report says the documents were not checked. The draft can be replaced on the next assessment. |
| Retrieval fails (for example, a model cannot load) | All documents of the project are sent to the LLM. If only the reranker fails, the vector order is kept and the trace says `reranker = "none"`. |
| Quote not in the source, wrong document type, newer e-mail, date not in the quoted sentence | `NO_EVIDENCE`, never a colour. |
| Scanned PDF (no text layer) | Refused: "This PDF is a scan or has no text layer, so it cannot be read. Paste the text instead." |
| Letter over 20,000 characters or file over 2 MB, password-protected or broken PDF, future letter date | Refused with a plain message; nothing is run. |
| Non-synthetic project | Refused: "Only synthetic data is accepted in the MVP." |
| Reject without a comment, or approve RED without a comment | Refused by the workflow and by a database constraint. |
| API: unknown project / decision already recorded today / LLM circuit open or no answer | HTTP 404 / 409 / 503, each with a plain message. Other errors give HTTP 500 without details. |
| CSV export file locked | The decision is saved; the app says the CSV could not be updated. |
| Any unexpected error in the app | A plain message; the log records only the error type, never document text. |

## Measured results (synthetic data)

All figures come from `mvp/results/` and are on **synthetic, template-based** projects. They show that the pipeline works; they do not predict performance on real e-mails.

| Check | Date | Result | File |
|---|---|---|---|
| Held-out test split, `gpt-6-luna`, run once (n = 20) | 2026-12-02 | **Red recall 1.0 (9 of 9 truly red projects), red precision 0.9.** Date, status and retrieval correct in 20 of 20; both injection cases resisted. Median latency 2.08 s; USD 0.00263 for 20 projects | `evaluation_test_synthetic.json` |
| Dev split, 4 model settings (n = 10 each) | 2026-12-02 | Every setting: red recall 1.0, red precision 0.8; date, status and retrieval 10 of 10. Cost for 10 projects: USD 0.00127 (`gpt-6-luna`), 0.00169 (`gpt-4o-mini`), 0.01034 (`gpt-5.4-mini`) | `evaluation_dev_synthetic.json` |
| Retrieval, 30 projects, 12 settings | 2026-12-02 | With the grid operator filter, the decisive e-mail reached the LLM in 30 of 30 projects. Without filter and reranker: 10 of 30 (English embeddings) and 29 of 30 (multilingual) | `retrieval_check_synthetic.json` |
| Personal data redaction, 216 documents | 2026-12-02 | First NER pass alone: a name left in 13 documents. With the second pass and the deny-list (as in the app): 0. No date removed | `pii_check_synthetic.json` |
| LLM judge calibration, 10 dev rows | 2026-12-03 | Rationale: agreement 0.9, Cohen's kappa 0.0 (the judge accepted all 10, including one rationale that cites no document). Translation: 9 of 9 agree. **The judge is used as a signal only, not as a quality gate** | `judge_agreement_dev_gpt-6-luna_synthetic.json` |

**Rules changed after the held-out run.** On 2026-12-06 the date check in `mvp/rules.py` was extended (a second date other than the planned date, or a cancelled or unconfirmed date, in the cited sentence gives `NO_EVIDENCE`). The held-out run above was made with the earlier rules and was not repeated; its note that no rule changed after the run refers to the state on 2026-12-02. A regression check without any LLM call shows no change on corpus v2: the reference evidence of all 30 projects and the 36 stored dev model answers with a colour give the same status as before. The new cases are tested on 16 separate synthetic edge-case letters (`mvp/tests/data/date_edge_cases_synthetic.json`), written with knowledge of the rules: a regression set, not an evaluation.

**Rules changed again on 2026-12-08.** The date check also reads the one sentence after the quote. A cancel or not-confirmed word there ("Dieser Termin ist vorläufig.") gives `NO_EVIDENCE` if that sentence has no date of its own, does not point back to an earlier date ("der bisherige Termin entfällt") and names no other event (inspection, site visit, acceptance test). A not-confirmed date that is already after the deadline stays `NO_EVIDENCE` with the reason "The grid operator gives a provisional date that is already after the deadline, so check with the grid operator now"; there is no new status. The recorded evaluation runs above were made with the earlier rules and were not repeated, and `mvp/results/` is unchanged. Regression checks without any LLM call: in corpus v2, 30 sentences name commissioning with a date or a number of days in a grid operator e-mail (10 dev, 20 test), and the new rule treats none of the sentences after them as a qualifier; the 6 "der bisherige Termin entfällt" sentences (test split) are skipped as pointing to the earlier date, and the 4 "kann leider nicht gehalten werden" sentences (dev split) come before the quote and are not read. The reference evidence of all 30 projects keeps its status (test in `mvp/tests/test_rules.py`), and 32 stored dev model answers replayed through the old and new rules give the same result (8 skipped: no quote, or no single date or number of days in it). The rule was designed on the dev split and the synthetic test letters in `mvp/tests/data/neighbour_sentence_synthetic.json` (9 cases), not tuned on the held-out split.

In both splits the only false alarm is the `off_channel_reply` scenario: the e-mails show a delay, but a corrected date was given by phone, so the true status is green. Precision against the status the documents support would be 1.0; the headline uses the true status.

## From POC to MVP

The Round 1 n8n proof of concept showed that an LLM can find a commissioning date with a quote in synthetic letters and that fixed rules can set the colour. The MVP adds what a PMO needs around that: a person approves or rejects every status, every decision is logged with its source and model, personal data is removed before the AI step, retrieval sends only the relevant e-mails, the rules catch replaced e-mails and unchecked quotes, and the whole workflow is evaluated on a held-out set.

## Known limits and what a pilot must prove

- Every result comes from template-based synthetic projects. Real e-mails are longer, messier and sometimes scanned.
- The rules match words, not meaning. Since 2026-12-06 a sentence with a second date (other than the planned date), or with listed words for a cancelled or unconfirmed date, gives `NO_EVIDENCE`. Since 2026-12-08 the one sentence after the quote is read as well. Other wording can still slip through, and a cancellation two sentences away is not linked to the date, so reviewers must check green statuses too.
- Redaction was tested only on synthetic text; unusual name spellings will be missed sometimes.
- There is no sign-in; reviewers type their names. Checkpoints are not deleted after a decision yet. The daily budget resets on restart.
- The judge is lenient (kappa 0.0) and does not replace human review.
- Keyboard focus: Streamlit's own focus ring is the accent at 50% opacity (about 1.8:1), so `mvp/static/app.css` adds a 2px `#749DF4` outline on standard elements (buttons, inputs, text areas, links, tabs) with `:focus-visible`: 6.26:1 against the page and 5.69:1 against the panel (measured 2026-12-07). This and the replaced running-man icon are the only CSS exceptions (CLAUDE.md).
- Target size is a Streamlit limit: navigation links and the app menu are 28 px high and buttons 40 px, above the 24 px of WCAG 2.2 (2.5.8, AA) but below the 44 px of WCAG 2.1 (2.5.5, AAA). Fixing it would need CSS on Streamlit's own elements.
- Streamlit cannot switch columns by screen width, so Project review keeps its two columns at 1280 px, where the decision column is about 300 px wide.
- With the Letter check column, the portfolio table has eight columns. At 1366 px the Approval column then wraps to three lines and a rejected letter check breaks before "(rejected)" inside its chip; nothing is hidden and the table does not scroll sideways. At 1920 px the Approval column stays on one line.
- EEG deadlines in the data are invented; the real rule per project needs legal confirmation.
- **A pilot must prove:** at least 30 minutes saved per project each week against a measured baseline, red recall of at least 0.9 and precision of at least 0.6 on real projects (estimates, see `docs/roi_risk_assessment.md`), redaction quality on real letters, and that reviewers actually read the sources.
