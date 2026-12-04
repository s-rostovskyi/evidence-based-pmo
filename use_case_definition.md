# Use case definition: weekly project status with evidence

**Status:** Round 2, 2026-12-03. The client is fictional. All project data is **synthetic**; figures are labelled **estimate**, **assumption**, **real** or **synthetic** and link to their source in this repository.

## 1. Business problem statement

A project can be reported green while a letter from the grid operator has already moved its commissioning date. We call this a "watermelon project": green outside, red inside ([decision log](docs/DECISIONS.md), 2026-11-29). The CEO learns about the delay late, after the buffer to the EEG realisation deadline is gone. For first-segment solar awards, a missed deadline can cost the award and a penalty under [§ 55(2) EEG](https://www.gesetze-im-internet.de/eeg_2014/__55.html) ([sector research](research/sector_research.md)). The CEO also sees AI as a black box, so any AI status must show its source and the rule behind it.

## 2. Company profile

| Item | Value | Label and source |
|---|---|---|
| Company | Developer and EPC contractor for solar parks and battery storage, based in Berlin | Fictional ([sector research](research/sector_research.md)) |
| Size | Medium-sized company (50–250 employees), about 120–150 employees | Estimate ([sector research](research/sector_research.md)) |
| Parallel projects | 25–40; the ROI model uses 32 | Estimate ([sector research](research/sector_research.md); [ROI assessment](docs/roi_risk_assessment.md), A1) |
| People in the process | About 12 project managers, 2 PMO staff and the CEO | Assumption ([ROI assessment](docs/roi_risk_assessment.md), A11) |
| Working language | English; grid operator and authority letters are in German | Assumption ([sector research](research/sector_research.md)) |
| Federal states | Brandenburg, Mecklenburg-Vorpommern, Sachsen-Anhalt and Sachsen | Assumption ([Round 1 decision](feedback/round1_decision.md)) |

## 3. Current state

Each week, project managers write status reports and the PMO consolidates them for the CEO. The colour comes from the project manager's judgement. Correspondence from grid operators and authorities sits in mailboxes and is not linked to the reported status, so a new date can be missed ([use cases](research/use_cases.md)).

| What it costs today | Value | Label and source |
|---|---|---|
| Reporting effort per project each week | 30–60 minutes, about 45 minutes in the middle | Estimate, author's estimate based on own project management experience; to be validated by the pilot baseline ([ROI assessment](docs/roi_risk_assessment.md), A6) |
| Internal labour cost | EUR 45 per hour | Real average, Destatis ([ROI assessment](docs/roi_risk_assessment.md), A3) |

Published benchmarks show that reporting takes real time in general. They come from vendor sources and describe project professionals in general, not this client or the energy sector ([Round 1 decision](feedback/round1_decision.md)):

| Benchmark | Source |
|---|---|
| 72% of project professionals spend half a day or more each month collating reports | Vendor source: Wellingtone, State of PM 2026 press release |
| Project managers spend about 3.7 hours a week on reporting tasks | Vendor source: Lucen survey, 375 self-selected respondents, 92% US, 2022 |
| Resource managers spend an average of 6.5 hours a week on reporting | Vendor source: Runn, 2026 State of Resource Management |

## 4. Proposed AI solution and system type

The system combines four parts:

1. **NLP extraction with citation.** An LLM reads the grid operator correspondence and returns the expected commissioning date, or the number of days it has moved, with the exact quote and the source document.
2. **Retrieval (RAG) with a reranker.** Local multilingual embeddings and a cross-encoder choose the relevant e-mails, so the LLM sees only a few documents. Personal data is replaced with placeholders before this step.
3. **Deterministic rules.** Code checks that the quote exists word for word in the source, calculates the buffer to the deadline and sets RED, AMBER or GREEN. If any check fails, the result is `NO_EVIDENCE`. **The AI does not set the colour.** Rules live in code, not in prompts.
4. **Human approval.** A project manager approves or rejects every draft. Rejecting, or approving a RED status, needs a comment. Only approved statuses reach the CEO report.

The working EU AI Act classification is minimal risk, with Art. 4 AI literacy ([EU AI Act assessment](docs/eu_ai_act_compliance.md)). How the MVP implements this is described in the [MVP documentation](mvp/mvp_documentation.md).

## 5. Key stakeholders

| Stakeholder | Interest | What they need to say yes |
|---|---|---|
| CEO (sponsor) | A portfolio view they can trust; cost; legal exposure | Every colour traceable to a source; a staged investment with a stop rule ([strategic plan](docs/strategic_plan.md)) |
| PMO lead (product owner) | Less consolidation work, consistent statuses | Drafts that save time and show their source; control over the final status |
| Project managers (users) | Workload; not being blamed for red projects; control over their status | The system assesses projects, not people; they approve or reject every draft |
| Works council (where one exists) | Monitoring of employees, purpose limitation | No person-level metrics; a works agreement before the pilot ([GDPR documentation](docs/gdpr_documentation.md)) |
| Data protection officer | Personal data in letters, AI provider, transfers | Redaction before every AI call; a DPIA and data processing agreements before real data |
| IT / security | Access to documents, hosting, accounts, API keys | Local or EU hosting; keys kept out of code; no new access beyond the pilot projects |
| Grid operators and authorities | Data sources, not users | Nothing; the system does not contact them or make them act faster |

## 6. Success criteria

Targets come from the pilot gate in the [strategic plan](docs/strategic_plan.md), section 4, and the [ROI assessment](docs/roi_risk_assessment.md). The column "Status" gives the result **measured on synthetic data** where one exists. It shows that the pipeline works; it is not proof of business value.

| Metric | Target | How measured | Status |
|---|---|---|---|
| Recall on truly red projects | ≥ 0.9 (estimate) | Pilot: the PMO lead labels truly red projects each week, with information the tool did not see | Measured on synthetic data: 1.0, 9 of 9 on the held-out test split, run once ([results](mvp/results/evaluation_test_synthetic.json)) |
| Precision on red flags | ≥ 0.6 (estimate) | Pilot: share of red flags that the labelling confirms | Measured on synthetic data: 0.9 on the held-out test split |
| Reporting time saved before review | Base case 20 minutes per project each week (estimate); pilot gate ≥ 30 minutes | Pilot: time logs against a 2–4 week pre-pilot baseline | Not measured; only a pilot can measure it |
| Coloured statuses with a verified source and quote | 100% | Code check on every draft; audit of the decision log | By design: no colour without a verified quote. On the synthetic test split, 18 of 20 drafts had a colour and all were verified; 2 were `NO_EVIDENCE` ([results](mvp/results/evaluation_test_synthetic.json)) |
| Statuses reviewed by a project manager before reaching the CEO | 100% | Decision log | By design: the workflow stops for every draft |
| Review time for false alarms | Measured and included in the business case; the ROI assumes 20 minutes per false alarm (estimate, A10) | Pilot: the same time logs | Not measured |

## 7. Out of scope

- Scoring, ranking or monitoring individual project managers. The system assesses projects, not people.
- Changing a status automatically without a project manager's approval.
- Making grid operators or authorities act faster. The product gives earlier warning only.
- Legal advice on EEG deadlines. The deadlines in the synthetic data are invented, and the rule for each real project needs legal confirmation.
- Real client data in this public repository.
- Penalty rules for stand-alone battery projects. The first-segment solar penalty rule must not be applied to them ([decision log](docs/DECISIONS.md)).

## 8. Evolution from Round 1 to Round 2

The use case was kept after Round 1 ([Round 1 decision](feedback/round1_decision.md)): none of the feedback questioned the problem or the use case. After the teaching staff feedback, Round 2 changed:

- **Dashboard:** reduced to five charts for the CEO, published on Tableau Public.
- **Missing evidence:** `NO_EVIDENCE` has its own line in the CEO report ("we don't know yet, and why"), separate from red.
- **German quotes:** the quote stays in German and is checked against the source; an English machine translation is shown for display only.
- **Penalties:** shown as insurance value beside the break-even, never added to the ROI.
- **From POC to MVP:** Round 1 was an n8n proof of concept ([POC documentation](n8n/poc_documentation.md)). Round 2 is a working MVP with human approval, a decision log, retrieval, redaction and an evaluation on a held-out synthetic set.
- **Model:** `gpt-4o-mini`, which OpenAI will shut down on 2027-01-14, was replaced by `gpt-6-luna`, with `gpt-5.4-mini` as fallback ([decision log](docs/DECISIONS.md), 2026-12-02).
