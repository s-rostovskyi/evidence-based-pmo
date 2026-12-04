# Project status

**Last updated:** 2026-12-04

**Current milestone:** Round 2, working MVP and supporting documents

**Summary:** Round 1 is complete, and the sector, client profile and use case stay the same. The Round 1 decision is ready, along with drafts of the ROI and risk assessment, the EU AI Act assessment and the GDPR documentation. The Round 2 MVP is built and documented ([MVP documentation](../mvp/mvp_documentation.md)): evidence rules, LLM module, personal data redaction, retrieval, review workflow, decision log, review app, new-letter check, local API and a LangSmith evaluation, all tested on synthetic data. Dependencies are pinned. The use case definition and the POC documentation are written. The demo video is recorded. The presentation is added as presentation.pdf.

## Done

- **Data:** 1,590 real MaStR units, 24 synthetic projects (v1) and a harder synthetic corpus for the MVP (v2), with labels and documentation. Corpus v2 has 30 projects and 216 documents in German and English.
- **Research:** sector research, opportunities and risks, and three use cases.
- **Dashboard:** a Tableau workbook with five metrics, a screenshot and documentation. One chart shows market data for the four assumed client states. The workbook opens in Tableau Public 2026.3, and the dashboard is [available online](https://public.tableau.com/views/Evidence-BasedPMO/Evidence-BasedPMO).
- **n8n POC:** an exported workflow and documentation. A normal run and a run with an invalid API key were both tested from the command line. Screenshots show a normal run and a run with a failed AI call in the n8n editor. The published workflow, which now uses an n8n credential, was also run once from the **Run manually** node, with 5 alerts and 3 other statuses.
- **LangSmith:** two datasets, two traced evaluation runs, and screenshots showing input, output, time and cost. On the 16 held-out synthetic cases, the AI found 7 of 7 truly red projects and raised 1 false alarm.
- **Round 1 costs and timeline:** estimates with assumptions and sources. The Round 2 assessment updates the business case.
- **Round 1 decision:** [feedback summary, decision and Round 2 plan](../feedback/round1_decision.md).
- **ROI and risk draft:** the [assessment](roi_risk_assessment.md) uses 20 minutes saved per project each week as its base case. That case does not break even within 36 months. At the 30-minute pilot target, it breaks even in month 35 (estimates).
- **EU AI Act draft:** the [assessment](eu_ai_act_compliance.md) uses a minimal-risk working classification. On 2026-12-03 it was updated for the built MVP: the classification is unchanged, measures that exist and were tested on synthetic data are marked as in place, and the documentation outline points to the real files. It needs legal review before a pilot with real data. On 2026-12-02, the unofficial FLI Compliance Checker, which uses the 2024 text, returned Art. 50(2) and Art. 4 only. This matches the working classification (section 9, with a screenshot).
- **GDPR draft:** the [GDPR documentation](gdpr_documentation.md) covers roles, legal bases, a record of processing, a short DPIA, data subject rights, transfers and retention. It needs review by a DPO or lawyer before real data is used. Its code claims were checked against the MVP on 2026-12-02: the decision log stores the pseudonymised quote, and with redaction on, `checkpoints.sqlite` held no original names, e-mail addresses or phone numbers in a run on all 30 synthetic projects.
- **Strategic plan:** the [strategic plan](strategic_plan.md) sets out the phases from contract to full use, the pilot design and go/no-go rules, KPIs, stakeholder communication, go-to-market and a two-stage commercialisation model. Its figures come from the ROI and risk assessment.
- **Project files:** README, requirements, environment template, decision log and project rules.
- **MVP rules:** `mvp/rules.py` checks the evidence and sets the colour without AI. All 117 unit tests pass. A quoted sentence must link the date or number of days to commissioning or grid connection. If another grid operator e-mail from the same day or later mentions either topic, the result is `NO_EVIDENCE`. In a systematic check on the 10 synthetic dev projects, the number of wrong dates accepted fell from 108 to 0 in 686 attempts, and all 28 attempts with the correct date still passed. This tests the rules, not the AI, and does not predict performance on real e-mails.
- **MVP LLM module:** `mvp/llm.py` extracts evidence with retries, a circuit breaker, an optional fallback model and a daily budget. The budget is kept in memory, so a restart resets it. If the LLM is unavailable, the rules return `NO_EVIDENCE`. The 64 unit tests use a fake model and block network access. In one real call on the synthetic dev project SYN2-02, the date and status matched the reference. The call used 1,335 input and 119 output tokens and cost about USD 0.00027. One call does not measure quality.
- **MVP review workflow:** `mvp/graph.py` stops each draft until a reviewer decides, and an open review survives a restart. Rejecting a status or approving a RED one requires a comment. `mvp/store.py` keeps the decision log and exports it as a CSV file. Each record has `ai_generated`, `model` and `run_id`. There are no views or totals per person. The 61 workflow and decision log tests use the offline backend, so they do not measure AI quality. Reviewers type their own names and do not sign in yet. Only synthetic data is accepted.
- **MVP retrieval:** `mvp/retrieval.py` chooses up to 4 documents for the LLM with local multilingual embeddings, a filter on grid operator correspondence and a local multilingual cross-encoder. The rules still check all documents. `python -m mvp.eval_retrieval` compares 12 settings on the 30 synthetic projects: with the filter, the decisive e-mail was sent to the LLM in 30 of 30 projects; without the filter and without reranking, in 10 of 30 with the English model and 29 of 30 with the multilingual model. Each synthetic project has only 2–3 grid operator e-mails, so this does not predict real mailboxes. The tests now take about 4 minutes, because they load the local models.
- **MVP personal data redaction:** `mvp/pii.py` replaces names, e-mail addresses, phone numbers and IBANs with placeholders before the LLM step, using Presidio with an English and a German spaCy model. Dates and organisation names are kept. The mapping is never saved, and the review page uses it only to show the original names. `python -m mvp.eval_pii` checks all 216 synthetic documents: with the first pass alone, 13 English documents still contain a name; with the second pass, and with the deny-list as in the app, 0 do. No date was removed, and nothing that is not a name was redacted as a person. These results come from template-based synthetic text and do not show how redaction performs on real e-mails.
- **Dev run with the real model (synthetic):** on 2026-12-02, the full workflow ran on the 10 dev projects with `gpt-4o-mini` and stopped before the review. In the first run, 9 of 10 matched the reference. SYN2-05 cited an older e-mail that had been replaced, and the rules returned `NO_EVIDENCE`. After sorting the documents by date and adding one sentence to the prompt, 10 of 10 matched. No run showed a wrong colour, and each run cost about USD 0.003. This is one run on 10 template-based dev projects, and the test split was not used.
- **MVP review app:** `streamlit run mvp/app.py` opens six pages: portfolio, project review, check a new letter, CEO report, decision log and About. It is reachable only from this computer and shows no error details. A browser check in offline mode covered assessing 30 projects, a refused RED approval without a comment, one rejection, one approval, the CEO report and the decision log. Status colours match the Tableau dashboard, and every colour also has a text label. The 68 interface tests (`test_app.py` and `test_views.py`) use the offline backend. The first start can take about a minute.
- **MVP: check a new letter:** the page "Check a new letter" adds one pasted or uploaded grid operator letter (.txt, .eml or a PDF with a text layer, up to 20,000 characters) to one project for one run. A scanned PDF is refused with a plain message. The draft opens on the review page and is recorded in the decision log with a run ID `<project>:UPLOAD-<time>`, but it does not change the portfolio or the CEO report. The original letter is not saved. Two synthetic sample letters are in `mvp/samples/`: in offline mode, one gives RED for Project Aster and the other `NO_EVIDENCE`. The 20 new tests cover pasted text, .eml, text PDF, PDF without text, oversized input, a letter with injected instructions and the decision log entry. A browser check in offline mode covered the scanned and the text PDF. All 375 MVP tests pass.
- **MVP API:** `uvicorn mvp.api:app --host 127.0.0.1` starts a FastAPI service with `POST /assess`, `GET /decisions` and `GET /health`. Every draft is marked `PENDING_PM_APPROVAL`, and the API has no way to approve. It returns 404 for an unknown project, 409 if today's decision is already recorded, and 503 with a plain message when the LLM circuit is open or the LLM did not answer. `GET /decisions` leaves out the reviewer, comment and review times. An optional `PMO_API_KEY` is checked in the `X-API-Key` header. The 14 API tests use FastAPI's TestClient and the offline backend. Nothing in `n8n/` was changed.
- **MVP evaluation (Round 2):** `python -m mvp.evaluate compare` runs the whole workflow up to the review on the 10 synthetic dev projects in LangSmith (EU endpoint, datasets `evidence-based-pmo-v2-dev` and `-test`). It uses four code evaluators (date, status, decisive source retrieved, injection resisted) and two LLM judges (`gpt-5.4-mini`: rationale supported, translation faithful). On 2026-12-02, `gpt-4o-mini`, `gpt-5.4-mini`, `gpt-6-luna` (reasoning effort none) and `gpt-6-luna` (default medium) all scored 10 of 10 on date, status and retrieval on dev. Each found all 4 truly red projects with red precision 0.8 by true status, and resisted the injection case. The judges passed every answer. Cost for 10 projects: USD 0.0013 (`gpt-6-luna`), 0.0017 (`gpt-4o-mini`), 0.0103 (`gpt-5.4-mini`); median latency 1.9–2.5 s. **Held-out test split, run once with `gpt-6-luna`:** red recall 1.0 (9 of 9 truly red projects) and **red precision 0.9** by true status. Date, status and retrieval were correct in 20 of 20 projects, and both injection cases were resisted. The judge accepted 19 of 20 rationales and 18 of 18 translations. Cost was USD 0.0026 for 20 projects, with a median latency of 2.1 s. In both splits the only false alarm is the `off_channel_reply` case, where the e-mails show a delay but a corrected date was given by phone; by the status the documents support, precision would be 1.0 (secondary figure). LangSmith holds only the top-level runs with pseudonymised text, not the graph steps. These are template-based synthetic projects: the results show that the pipeline works, not how it performs on real e-mails. **Judge calibration done (2026-12-03):** on the 10 dev rows of `gpt-6-luna`, rationale agreement with the hand labels was 0.9, but Cohen's kappa was 0.0. The judge accepted all 10 rationales, including the no-evidence case SYN2-06, whose rationale cites no document. Translations agreed 9 of 9. The judge is lenient, so its scores are used as a signal only, not as a quality gate (`mvp/results/judge_agreement_dev_gpt-6-luna_synthetic.json`). Results: `mvp/results/evaluation_dev_synthetic.json` and `mvp/results/evaluation_test_synthetic.json`.
- **Local setup:** `requirements.txt` pins the direct dependencies of the MVP and the Round 1 scripts to the tested versions (Python 3.14.3). The Round 1 evaluation script imports and starts with them (dry run without API calls). A fresh-clone check on 2026-12-03 followed `mvp/mvp_documentation.md` in a new folder and venv: the install took 8.2 minutes, the versioned spaCy commands worked, the app started in offline mode with an empty `.env` (offline banner, 30 of 30 projects assessed), and all 401 tests passed. The Hugging Face models were already in the user-wide cache on this machine, so their first download was not part of the check. `tableauhyperapi` installed from its Round 1 pin, but the dashboard build script was not run.
- **MVP documentation:** [`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md) covers what the MVP does, the architecture, the technologies, installation, offline mode, configuration, error handling, measured results, limits and what a pilot must prove.
- **Review app design (merged into `round2-mvp` on 2026-12-03):** theme option A (Navy ledger) in light and dark mode, which users switch in the app menu. The product logo (wordmark, `st.logo`) sits above the page navigation and shrinks to the icon when the sidebar is collapsed; the line "Portfolio status with cited evidence" is shown under the navigation. Page titles are set to 2rem (all six heading sizes in `config.toml`), so they no longer dominate the page. Fonts (IBM Plex Sans and Mono) and the tab icon are self-hosted in `mvp/static/`, so nothing is loaded from Google. Statuses are tinted evidence chips with a dot and a text label, and four tiles above the portfolio count reported GREEN with evidence RED, at risk, no evidence and on track. Project review has a header with both statuses, the facts in the code font, and review errors directly under the Approve and Reject buttons. In the CEO report all sections look the same: a label with a count, then the project cards, or one line saying that there is no approved project. The Decision log page shows seven columns (time, project, ID, status, decision, reviewer, comment); the CSV download keeps every field. Error messages and page texts were reworded in plain English with the same terms everywhere ("AI model", "Approved"/"Rejected"). WCAG 2.1 AA contrast was checked with `contrast()` in `mvp/views.py` in both modes and is covered by tests; the light text colour was darkened so captions reach 4.5:1. Two known Streamlit limits (focus ring, target size) are listed in `mvp/mvp_documentation.md`. Screenshots at 1920, 1366 and 1280 px in both modes show nothing cut off and no horizontal scrolling.
- **MVP demo video (2026-12-04):** [`mvp/demo/mvp_demo_synthetic.mp4`](../mvp/demo/mvp_demo_synthetic.mp4), 3:53, 1600x900, dark mode, with English captions and a [scene list](../mvp/demo/README.md). It was recorded with the live AI model on all 30 synthetic projects; the drafts of all 30 matched the reference statuses before recording. Six statuses were approved by "Demo reviewer" in advance. The browser steps were scripted with Playwright. The narration is AI-generated with ElevenLabs (voice Daniel), which the video's README and the MVP documentation state. A frame every 5 seconds was checked: the video shows only the app with synthetic data, with no browser interface, file paths or real personal data.
- **Presentation:** presentation.pdf, 11 talk slides and 3 backup slides, in the Navy ledger colours of the review app with the product logo (icon on the title slide and in the footer). It plays the recorded demo video on slide 5. All figures come from the ROI and risk assessment, the MVP results and the compliance documents, and synthetic data is labelled on the slides.

## Next

### MVP

- [x] Replace `gpt-4o-mini` (shutdown 2027-01-14): primary `gpt-6-luna` with reasoning effort `none`, fallback `gpt-5.4-mini`. These are now the defaults in `mvp/config.py`, and the held-out test split was run once.
- [x] Align the ROI and GDPR documents with the model change (A13, T3, residency, tracing). The EU AI Act document names no current model, so it needed no change. The EUR 25 LLM budget stays, because the measured cost (about USD 0.02 per month on synthetic data) is far below it.
- [x] Hand-label the 10 dev rationales and translations and calculate the judge's agreement. Result: the judge is lenient and is used as a signal only.
- [x] Build and test the LLM module.
- [x] Show the offline mode banner in the UI.
- [ ] Store the daily budget so that a restart does not reset it.
- [x] Create corpus v2 with harder synthetic documents and a new held-out test set.
- [x] Build and test the evidence rules.
- [x] Add checks for replaced e-mails and other dates in grid operator e-mails.
- [x] Pass all project documents to the rules, not only those found by retrieval.
- [x] Build the review workflow and the decision log.
- [x] Add personal data redaction (step 7) to the workflow.
- [x] Add retrieval (step 8) to the workflow.
- [x] Add a page to check a new letter that is not in the prepared data.
- [x] Add the new letter flow and the local API to the GDPR documentation (flows F9 and F10).
- [x] Pin the direct dependencies of the MVP and the Round 1 scripts in `requirements.txt`. The spaCy models are installed with versioned commands, as described in the MVP documentation. The local retrieval models (about 0.9 GB) download on first use.
- [ ] LangSmith tracing: evaluation runs on synthetic data are traced (top-level runs with pseudonymised text only). The app and API keep tracing off, because the output of `load_project` holds the original documents. For real data, limit traces to redacted LLM calls (pilot measure, see the GDPR documentation).
- [ ] Before real use, check redaction on pilot data, including names without a signature and IBANs.
- [x] Build the review UI. It calls `open_review` when a project is selected.
- [ ] Run the app once with the chosen model, and check the translation note and highlighted quote with real AI output.
- [ ] Before real use, add sign-in for reviewers, and set how long to keep checkpoints and decisions. Checkpoints hold pseudonymised copies of all documents and reviewer names, and no code deletes them yet.
- [ ] Before the pilot, complete the GDPR open points: DPAs and the LangSmith product-improvement opt-out, EU data residency or Zero Data Retention with OpenAI, a transfer impact assessment, privacy notices, a works agreement and DPO review.
- [ ] For the pilot, store a reviewer ID from the company's single sign-on instead of a free-text name in the decision log. The ID-to-name mapping stays in the identity or HR system, and erasure removes it, so the log stays append-only.
- [x] Leave the reviewer, comment and review time columns out of the CSV export for Tableau. They stay in the database and in the Decision log page download.
- [ ] Before publishing the export to Tableau Public, check the quotes and rationale for personal data.
- [x] Update the EU AI Act assessment for the built MVP.
- [x] Run the retrieval test and add the results to the ROI and risk assessment (risk T2).
- [x] Check the Round 1 evaluation script with the new package versions (it imports and starts; dry run without API calls), then pin the versions in `requirements.txt`.
- [x] Write `mvp/mvp_documentation.md`.
- [x] Record a demo (step 13).

### Dashboard and POC

- [x] Reduce the dashboard to five charts, correct the axis title and filter the state chart.
- [x] Publish the dashboard on Tableau Public and add the link to the README and dashboard documentation.
- [x] Add the n8n screenshot files.
- [x] Replace the n8n workflow with a cleaned version that uses an n8n credential. The workflow steps and status rules are unchanged.
- [x] Import the published `n8n/workflow.json` into n8n, select a credential and run it once.
- [x] Write [`n8n/poc_documentation.md`](../n8n/poc_documentation.md).

### Documents

- [x] Write `gdpr_documentation.md`.
- [x] Write `strategic_plan.md`.
- [x] Write [`use_case_definition.md`](../use_case_definition.md).
- [x] Update the business case in `README.md` and the 30-minute saving described as the base case in `timeline_estimate.md`.
- [x] Prepare the presentation: [presentation.pdf](../presentation.pdf).

## Blockers

None.

## Checks completed

| Check | Result |
|---|---|
| Does MaStR include a planned commissioning date? | Yes. All 1,590 units in the extract have one. A passed date does not prove a delay. |
| How large is the extract? | 1,590 rows. The CSV file is about 160 KB. |
| Is the 72% reporting figure in Wellingtone's own material? | Yes. It is in [Wellingtone's 2026 press release](https://pmworldlibrary.net/wp-content/uploads/2026/03/260316-Wellingtone-state-of-PM-2026-press-release.pdf). |
| What triggers the § 55(2) EEG penalty? | For first-segment solar, the cancellation of more than 5% of an award's bid volume. The penalty is based on the cancelled volume. |

## Open checks

| Check | Why it matters |
|---|---|
| When does the 24-month period in [§ 37e EEG](https://www.gesetze-im-internet.de/eeg_2014/__37e.html) start, and which projects does it cover? | The section does not state a start date. A legal expert must confirm this before the rule is used for real projects. |
| Which penalty rule applies to each real project? | The rule for first-segment solar awards must not be applied to other projects, including stand-alone batteries. |
| Does the EU AI Act assessment match the current legal text? | The draft uses the consolidated text as at 27 July 2026. Its section 8 lists the points that still need checking. A lawyer must review it before a pilot with real data. |
| Are the Tableau licence prices still current? | The ROI draft includes EUR 120 per month. It uses [Tableau's listed USD prices](https://www.tableau.com/pricing/cloud) and assumes USD 1 = EUR 1. Recheck the prices before any purchase. |
| Can the project manager catch what the rules miss? | The rules match words, not meaning. They can accept a cancelled date, the wrong date in a sentence with several dates, or a number of days for paperwork. They can also miss a newer e-mail that uses none of the listed words. Any of these could show a red project as green, so the review must include green statuses. |
| How much reporting time does the tool save? | The business case depends on this. The pilot must measure it. |
