# Round 1 Decision

**Date:** 2026-11-30
**Input:** written Round 1 feedback.

## Feedback summary

- **What worked:** data labels, the gap between team-reported and evidence-based statuses, the evaluation method, failure handling and the evidence rule. The review also valued the business case for stating its limits and treating penalties separately.
- **Research:** the size of the client's problem needs support from published figures on reporting effort.
- **Dashboard:** it needs a public version, a clearer axis title, readable labels on chart 3 and fewer charts for the CEO.
- **POC:** the documentation needs to show the workflow in n8n. Harder test documents are needed before the scores say much about quality.
- **Costs:** Tableau licences need to be included.
- **Optional ideas:** report missing evidence separately, add English translations to German quotes, show the penalty scenario beside the break-even, and limit chart 4 to the client's regions.

## Decision

**KEEP** the industry, the company profile and the use case.

## Why

- None of the feedback questions the problem or the use case. The weak points are in evidence for the problem size, the dashboard's communication layer and the difficulty of the test data. All three can be fixed inside the current direction.
- The core promise, "no evidence, no colour", was well received. Changing the use case now would discard a strong element and the work already built on it.
- The sector still has the properties that made us choose it: a public registry (MaStR), a legal deadline with a financial cost (EEG), and a documented grid-connection problem.

## What changes for Round 2

Each line below answers one feedback point. "Done" means it is already in the Round 2 drafts; "planned" means it is scheduled for Round 2. Chart numbers refer to the Round 1 dashboard.

| Feedback point | Change | Status |
|---|---|---|
| Evidence for the size of the problem | Add external benchmarks for reporting time to the ROI document, clearly marked as vendor or survey data and not as the client's numbers (see below). Use 20 minutes saved per project each week as the base case (**estimate**) and 30 minutes as the pilot target. Measure a baseline at the start of the pilot. | Done (ROI draft) |
| Public dashboard version | Publish the workbook to Tableau Public and link it from the README and the dashboard documentation. See the [public dashboard](https://public.tableau.com/views/Evidence-BasedPMO/Evidence-BasedPMO). | Done |
| Axis title | Rename the axis to "Share of units past planned date (%)". | Done |
| Readability of chart 3 | Remove chart 3 from the CEO view (see next line). Chart 2 still shows how many units have passed their planned date; capacity by year is no longer shown. | Done |
| Number of charts for the CEO | Reduce the CEO view to five charts: 2 (share past planned date), 4 (capacity past date, filtered to the client's states), 5 (reported versus evidence status), 6 (reported green but flagged red) and 7 (real risks, false alarms, missed risks) (Round 1 numbering; charts 1-5 in the current dashboard). Chart 1 (market size) moves to the documentation as context. | Done |
| Regional focus of chart 4 | Filter chart 4 to the federal states where the fictional client builds: Brandenburg, Mecklenburg-Vorpommern, Sachsen-Anhalt and Sachsen (**assumption**, stated on the chart). In the real MaStR extract, these four states hold about 1,270 MW of the 3,585 MW past its planned date, led by Mecklenburg-Vorpommern with about 560 MW. | Done |
| Workflow shown in n8n | Import the workflow into n8n, run it from the canvas, and add a screenshot of a successful run and of the run with a failed AI call. Check the screenshots for keys and account identifiers before committing. Screenshots: [successful run](../n8n/screenshots/canvas_run.png), [alert drafts (synthetic)](../n8n/screenshots/draft_alert_output_synthetic.png), [failed AI call](../n8n/screenshots/fail_safe.png). | Done (screenshots taken) |
| Difficulty of the test data | Build a harder synthetic corpus (v2) with 30 projects: distractor dates, superseded dates, relative deadlines ("N days after"), missing evidence, personal data and prompt-injection text inside documents. Create a new held-out test set from v2 and never tune prompts on it. Report results with their limits. | Done in the MVP: held-out test split run once ([`mvp/results/evaluation_test_synthetic.json`](../mvp/results/evaluation_test_synthetic.json); results and limits in [`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md#measured-results-synthetic-data)) |
| Tableau licence cost | Add Tableau Cloud licences (1 Creator, 3 Viewers) to running costs. | Done (ROI draft) |
| Visibility of missing evidence | Show `NO_EVIDENCE` as a grey status with its own line in the CEO report and in the MVP portfolio view ("we don't know yet, and why"), separate from red. The rule already exists in code; Round 2 makes it visible. | Done in the MVP: "No evidence: we don't know yet" section in the CEO report ([`mvp/views.py`](../mvp/views.py)) |
| German quotes and translations | Keep the extracted quote in the original language and show an English translation next to it. Only the original quote counts as evidence and is checked against the source text; the translation is labelled as machine-generated. Add a small set of German-language letters to corpus v2 so this is tested. | Done in the MVP: the rules check only the original quote ([`mvp/rules.py`](../mvp/rules.py)); the translation is labelled as machine-generated and shown for display only ([`mvp/views.py`](../mvp/views.py)) |
| Penalty scenario beside the break-even | Add one table to the ROI document that shows break-even on time saved and, beside it, the avoided-penalty scenario as "insurance value" with explicit probabilities. The two are never added together. | Done (ROI draft) |

### External benchmarks for reporting time

These numbers describe project professionals in general, not this client or the energy sector. Most come from software vendors. They show that reporting takes real time; they do not replace the pilot measurement.

| Benchmark | Source | Limits |
|---|---|---|
| 72% of project professionals spend half a day or more each month collating reports. | [Wellingtone, State of PM 2026 press release](https://pmworldlibrary.net/wp-content/uploads/2026/03/260316-Wellingtone-state-of-PM-2026-press-release.pdf) | Global, sample size not stated in the release. Wellingtone sells PM services. |
| Project managers spend about 3.7 hours a week on reporting tasks. | [Lucen (formerly Office Timeline) survey](https://www.lucensoftware.com/blog/study-how-to-save-time-and-money-in-project-reporting) | 375 self-selected respondents, 92% US, fielded 2022. Vendor marketing. |
| Resource managers spend an average of 6.5 hours a week on reporting. | [Runn, 2026 State of Resource Management](https://www.runn.io/blog/resource-managers-lose-1-day-a-week-to-reporting) | Resource managers, not project managers. Sample size not stated. Vendor marketing. |

**How they relate to our assumption (estimate):** the [ROI and risk assessment](../docs/roi_risk_assessment.md) is the source for these figures. It puts today's reporting effort at about 45 minutes per project each week, the middle of a 30–60 minute range (author's estimate based on own project management experience; to be validated by the pilot baseline). The 20-minute base case is about 45% of that effort. The 30-minute pilot target is two thirds of it, so it is ambitious. The benchmarks above are only a cross-check; they do not set these figures. The saving is not proven. The pilot therefore starts with a baseline measurement, and the decision is to stop if it shows a saving of less than 20 minutes.

## Round 2 focus

- **POC documentation:** the workflow steps and status rules stay the same. API access now uses an n8n credential. The n8n screenshots (normal run and failed AI call) have been taken. Add a short `poc_documentation.md` that explains what the POC does and how the MVP builds on it. The POC keeps `gpt-4o-mini`; the MVP uses a replacement model, because OpenAI lists `gpt-4o-mini` as deprecated.
- **MVP scope:** for each project, retrieve the relevant passages, extract the deadline evidence with an exact quote, let code verify the quote and set the colour (or `NO_EVIDENCE`), and let the project manager approve or reject the status with a logged comment. Built with LangGraph, retrieval with a reranker, Presidio for personal data, Streamlit for the review screen, and LangSmith for traces and evaluation on the corpus v2 held-out set.
- **Compliance priorities:** working classification stays minimal risk plus Art. 4 (AI literacy), with documented checks against Annex III points 2 and 4. As a precaution, each AI-generated draft is marked as AI-generated in the decision log (Art. 50(2)). GDPR documentation covers personal data in correspondence, Presidio masking and a DPA with the model provider.
- **ROI priorities:** count months from contract signature, include Tableau, legal review and AI-literacy training, show the pilot gate as the decision the CEO makes now, add the external benchmarks above, and show penalties as insurance value beside the break-even.
- **Strategy priorities:** a pilot on 5–8 projects (estimate) with a pre-pilot baseline, success thresholds set in advance and an explicit stop rule before any roll-out.

## What we deliberately do not change

- Deterministic code sets the colour; the LLM never does.
- Avoided penalties stay out of the ROI figure.
- The system assesses projects, not people.
- Results on synthetic data are presented as proof that the pipeline works, not as proof of business value.
