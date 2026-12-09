# ROI and risk assessment

**Status:** draft for Round 2, prepared 2026-11-30. All figures are **estimates** unless a source is linked. VAT is not included. Results on synthetic data show that the pipeline works; only a pilot can show business value.

This document updates [`cost_estimation/cost_analysis.md`](../cost_estimation/cost_analysis.md) from Round 1. The section [Changes since Round 1](#changes-since-round-1) lists what moved and why.

## Summary for the CEO

| Question | Answer (base case: 20 minutes saved per project each week) |
|---|---|
| Upfront cost, from prototype to roll-out | **EUR 41,293** |
| Ongoing cost after roll-out | **EUR 1,078 per month** |
| Value of net reporting time saved | **EUR 1,387 per month** at full use |
| ROI at 12 months | **−78%** |
| ROI at 36 months | **−42%** |
| Break-even | **Not within 36 months** (month 139 if nothing changes) |
| Pilot target that makes the case positive | **30 minutes** saved per project each week: ROI +2% at 36 months, break-even in month 35 |
| Cost to reach the go/no-go decision after the pilot | **About EUR 30,700** |

**Plain reading.** On reporting time alone, the realistic base case does not pay back. The tool pays back within three years only if the pilot shows that it saves 30 minutes per project each week, about two thirds of today's estimated 45 minutes, or if the portfolio has about 56 projects or more. At 45 minutes, ROI at 36 months is about +67%. At 15 minutes, the project never pays back.

The investment the CEO is asked to approve now is the **pilot**, not the full roll-out. The pilot measures the one figure that decides the business case and has an explicit stop rule. Avoided EEG penalties are shown next to break-even as **insurance value**, and are **not** counted in the ROI, because their probabilities are unknown.

## How the figures are calculated

- **ROI formula:** `ROI = (Net benefit / Total cost) × 100`, where `Net benefit = Value of time saved − Total cost` over the period.
- **Total cost** over a period = all upfront cost + ongoing cost for the months in that period.
- **Clock:** months are counted from **contract signature**, because that is when the client starts paying. The phases follow [`timeline_estimate.md`](../cost_estimation/timeline_estimate.md), rounded to whole months:

| Months | Phase | Share of full benefit |
|---|---|---|
| 1–2 | Prototype and pilot preparation | 0% |
| 3–4 | Pilot on 6 of 32 projects | 6 / 32 = 19% |
| 5 | Roll-out (projects added in groups) | 50% (**estimate**) |
| 6–36 | Full use | 100% |

- Tool subscriptions and hosting are paid from month 1. External support starts at month 6 and stays at one day per month in the base case.
- Round 1 counted from the end of roll-out and assumed full benefit from day one. That view is kept as a comparison in [ROI by scenario](#roi-by-scenario).
- The model is simple enough to rebuild in a spreadsheet: each month, add `net hours × hourly cost × share of full benefit` to value and `tools + hosting (+ support from month 6)` to cost.

## Assumptions

| # | Assumption | Value | Label | Source or reasoning |
|---|---|---|---|---|
| A1 | Projects in the portfolio | 32 | estimate | Middle of the client profile's 25–40 range ([DECISIONS](DECISIONS.md)) |
| A2 | Status checks per month | 138.7 | estimate | 32 × 52 ÷ 12, one check per project per week |
| A3 | Internal labour cost | EUR 45 per hour | real (average) | Destatis via [Tagesspiegel, 29 Apr 2026](https://www.tagesspiegel.de/wirtschaft/45-euro-pro-stunde-arbeitskosten-in-deutschland-deutlich-uber-eu-durchschnitt-15536186.html): average cost per hour worked in 2025, industry and services. Not specific to project managers. |
| A4 | Internal labour cost, high case | EUR 56 per hour | estimate | Median salary in energy supply of EUR 77,522 in 2025 ([Destatis](https://www.destatis.de/DE/Presse/Pressemitteilungen/2026/04/PD26_113_621.html)) × 1.2 employer on-cost (**estimate**) ÷ 1,650 productive hours per year (**estimate**) |
| A5 | External day rate | EUR 824 (EUR 103 × 8 h) | real rate, estimated day | [freelancermap 2026](https://www.freelancermap.com/blog/freelance-market-study-germany/): average IT freelance rate in DACH. "Management & IT consulting" averages EUR 121 per hour, so this may be low. |
| A6 | Current reporting effort | 30–60 min per project each week | estimate | Author's estimate based on own project management experience; to be validated by the pilot baseline. Not a published source. |
| A7 | Time saved before review | **20 min** per project each week (low 15, pilot target 30, high 45) | estimate | **The central assumption.** About 45% of the midpoint of A6, close to PwC's projected 40% (see [Is 20 minutes realistic?](#is-20-minutes-realistic)). Not measured; the pilot measures it against a baseline. |
| A8 | PM review time | 5 min per check | estimate | |
| A9 | False alarm rate | 2 in 24 checks | synthetic | All 24 synthetic evaluation cases from Round 1 ([`langsmith/`](../langsmith/README.md)). Real documents will differ. |
| A10 | Extra time per false alarm | 20 min | estimate | |
| A11 | People trained (AI literacy, Art. 4 EU AI Act) | 15 people × 3 h | estimate | About 12 project managers, 2 PMO staff and the CEO (**assumption** about the client's structure) |
| A12 | External legal and data protection review | EUR 3,000 | estimate | DPIA review and works agreement support. Not priced from a source. |
| A13 | LLM API budget | EUR 25 per month | estimate | Synthetic test run: about USD 0.015 per month with `gpt-4o-mini` (Round 1). The primary model is now [`gpt-6-luna`](https://developers.openai.com/api/docs/models/gpt-6-luna): USD 0.10 / 0.50 per million input / output tokens, plus USD 0.125 per million cache-write tokens (checked 2026-12-02). The fallback [`gpt-5.4-mini`](https://developers.openai.com/api/docs/models/gpt-5.4-mini) costs USD 0.75 / 4.50 (checked 2026-12-02). Measured on synthetic data in the Round 2 evaluation: USD 0.0026 for 20 project checks with `gpt-6-luna`, about USD 0.00013 per check, so about USD 0.02 per month for 32 projects checked weekly (cache writes not counted). The budget allows for much longer real documents and RAG context. |
| A14 | Exchange rate | USD 1 = EUR 1 | estimate | Kept from Round 1 for simple planning; not a market rate |
| A15 | Pilot size | 6 projects | estimate | Middle of the planned 5–8 |

## Upfront costs

| Item | Calculation | EUR |
|---|---|---|
| Prototype hardening (from the Round 2 MVP) | 10 days × 824 | 8,240 |
| Pilot preparation, setup and support | 14 days × 824 | 11,536 |
| Roll-out | 10 days × 824 | 8,240 |
| External legal and data protection review | A12 | 3,000 |
| Internal project time | 80 h × 45 | 3,600 |
| AI literacy training | 15 × 3 h × 45 | 2,025 |
| Contingency | 15% × (external work + legal review) = 15% × 31,016 | 4,652 |
| **Total** | | **41,293** |

## Ongoing costs

| Item | Basis | EUR per month |
|---|---|---|
| LLM API | A13 | 25 |
| n8n Cloud Starter (scheduling) | [EUR 20](https://n8n.io/pricing/), billed annually (Round 1 check) | 20 |
| LangSmith Plus, 1 seat | [USD 39](https://www.langchain.com/pricing) (Round 1 check) | 39 |
| Hosting for Streamlit, FastAPI and vector store, EU region | estimate | 50 |
| Tableau Cloud: 1 Creator + 3 Viewers | [USD 75 + 3 × 15](https://www.tableau.com/pricing/cloud), Standard, billed annually | 120 |
| External support and maintenance | 1 day × 824 (estimate) | 824 |
| **Total** | | **1,078** |

Support is 76% of the running cost. In the base case, the value of time saved (EUR 1,387 per month) is only EUR 309 per month above the running cost, which is why the upfront cost takes so long to recover.

## Quantified business value

| Step | Base case |
|---|---|
| Gross time saved | 32 × 20 min × 52 ÷ 12 = 46.2 h per month |
| minus PM review | 138.7 × 5 min = 11.6 h |
| minus false alarms | 138.7 × 2/24 × 20 min = 3.9 h |
| **Net time saved** | **30.8 h per month** |
| **Value** | 30.8 × EUR 45 = **EUR 1,387 per month** |

### Is 20 minutes realistic?

No published study measures time saved by an AI status assistant in a solar or storage developer. The closest public figures are below. All of them come from vendors that sell reporting tools, so they may overstate the problem.

| Source | Figure | Type | Limits |
|---|---|---|---|
| [Wellingtone, State of Project Management 2026](https://pmworldlibrary.net/wp-content/uploads/2026/03/260316-Wellingtone-state-of-PM-2026-press-release.pdf) | 72% of project professionals spend half a day or more each month collating reports | Survey | Vendor. The press release does not state the sample size or when the survey closed. Gives a lower bound bracket, not hours per week. |
| [Lucen Software (formerly Office Timeline)](https://www.lucensoftware.com/blog/study-how-to-save-time-and-money-in-project-reporting) | 3.7 hours per week spent creating reports | Survey, 375 professionals, September 2022, 92% in the US | Vendor. Self-reported. Older and mostly US. |
| [PwC](https://www.pwc.com/us/en/tech-effect/innovation/automate-pmo-status-reporting.html) | About 40% less administrative project overhead from automated status reporting | Projection, not a measurement | Vendor. No sample. |

**Cross-check against A6** (author's estimate based on own project management experience; to be validated by the pilot baseline). Today's effort is 30–60 minutes per project each week, about 45 minutes in the middle. A saving of 20 minutes is about 45% of that, close to PwC's projected 40%. The pilot target of 30 minutes is two thirds of the midpoint and the whole of the low end, so it is ambitious, not a safe expectation.

**Cross-check against the Lucen survey (3.7 h/week per PM):** with about 12 PMs (A11) and 32 projects, each PM has about 2.7 projects. Across those projects, saving 30 min per project each week would be about 36% of the 3.7 hours, and saving 20 min about 24%. This is a separate check with a different starting point. The base case uses today's estimated effort of 45 min per project each week (A6). Measured against that, 20 min is about 45% and 30 min is two thirds.

**Conclusion.** No benchmark is independent or measured, and none is specific to energy project development. That is why the pilot starts by measuring a baseline: each pilot PM logs reporting time for 2–4 weeks before using the tool, and the business case is recalculated with the measured figure.

**Time saved is capacity, not cash.** It lowers cost only if the company uses the hours for other work or avoids a hire. The CEO should decide in advance what the freed time is for, otherwise the value stays on paper.

## ROI by scenario

Labour cost EUR 45 per hour. Months counted from contract signature.

| Scenario | Minutes saved per project-week | Value 36 m (EUR) | Cost 36 m (EUR) | ROI 12 m | ROI 36 m | Break-even |
|---|---|---|---|---|---|---|
| Low | 15 | 27,625 | 75,981 | −86% | −64% | Never (value barely above running cost) |
| **Base** | **20** | **44,200** | **75,981** | **−78%** | **−42%** | **Month 139** |
| Pilot target | 30 | 77,350 | 75,981 | −62% | +2% | Month 35 |
| High | 45 | 127,075 | 75,981 | −37% | +67% | Month 19 |

With labour cost at EUR 56 per hour (A4), the base case gives −74% at 12 months, −29% at 36 months and break-even in month 71.

**Comparison with Round 1 method** (clock starts at go-live, full benefit from month 1, base case of 20 minutes): −69% at 12 months, −38% at 36 months. Round 1 assumed 30 minutes and gave a break-even but no ROI. Recalculated from Round 1 inputs, ROI is −45% at 12 months and +11% at 36 months.

## Break-even

- **Base case (20 minutes):** month 139 after contract signature if support stays at one day per month. In practice, this means the case does not pay back on reporting time alone.
- **Minimum time saved to break even within 36 months:** 30 minutes per project each week at EUR 45 per hour, or about 26 minutes at EUR 56 per hour.
- **Minimum portfolio to break even within 36 months at 20 minutes:** about 56 projects.
- **Break-even within 12 months** would need about 68 minutes per project each week, more than today's whole reporting effort. This document does not promise it.

### Break-even and insurance value, side by side

The ROI counts only reporting time. Avoided EEG penalties are shown next to it as **insurance value**: a benefit that may or may not happen, never added to the ROI. Details and caveats are in [Insurance value: avoided EEG penalties](#insurance-value-avoided-eeg-penalties-not-included-in-roi).

| | Reporting time (in ROI) | Insurance value (outside ROI) |
|---|---|---|
| What it is | Hours saved by PMs and the PMO | Lower chance of losing an award to a missed realisation deadline |
| Evidence today | Author's estimate based on own project management experience; to be validated by the pilot baseline. Vendor benchmarks are used as a cross-check. | None; needs client history and legal confirmation |
| Base case (20 min) over 36 months | Net −EUR 31,781 (ROI −42%) | Gap closed if early warning lowers the chance of a full 20 MW cancellation by **1.1 percentage points per year** |
| Low case (15 min) over 36 months | Net −EUR 48,356 (ROI −64%) | Gap closed at **1.6 percentage points per year** |
| Pilot target (30 min) over 36 months | Net +EUR 1,369 (ROI +2%), break-even month 35 | Not needed to break even |
| Covers the yearly ongoing cost (EUR 12,936) on its own | | At **1.3 percentage points per year** on one 20 MW award |

**How to read it.** In the base case, reporting time does not carry the investment on its own. The CEO says yes to a roll-out only if the pilot reaches the 30-minute target, or if the CEO judges that earlier warning lowers the chance of losing a large award by at least about 1 percentage point per year. That judgement is the CEO's; this project cannot prove it.

## Sensitivity

Base case (20 minutes) unless stated.

| Change | ROI 36 m | Break-even |
|---|---|---|
| Base | −42% | Month 139 |
| Time saved 30 minutes (pilot target) | +2% | Month 35 |
| Time saved 45 minutes | +67% | Month 19 |
| 60 projects instead of 32 | +9% | Month 32 |
| 40 projects instead of 32 | −27% | Month 68 |
| 25 projects instead of 32 | −55% | Never |
| Labour cost EUR 56 per hour | −29% | Month 71 |
| Support reduced to 0.5 day per month from month 13, after the system has stabilised (scenario, not the base case) | −33% | Month 67 |
| Support halved to 0.5 day per month from the start | −30% | Month 63 |
| Legal and data protection review doubled to EUR 6,000 (A12) | −44% | Month 151 |
| 30 people trained instead of 15 (A11) | −43% | Month 146 |

The base case keeps support at one day per month for the full 36 months. Lower support after the first year is plausible once the system is stable, but it is not measured, so it is shown only as a scenario. The legal review and training figures (A11, A12) are rough estimates without a quote; doubling them does not change the conclusion.

**What this shows.** Time saved decides the case, then portfolio size, then the support contract. LLM API cost is irrelevant to the result: even 10 times the budget adds less than EUR 9,000 over three years. On reporting time alone, the product suits developers with roughly 55 or more parallel projects, or teams where it saves at least 30 minutes per project each week, about two thirds of the estimated 45 minutes.

## What the CEO decides now: a staged investment

| Gate | Spend up to the gate (EUR) | Decision |
|---|---|---|
| Gate 0: baseline check (first 2–3 weeks of pilot preparation) | About 1,650 (**estimate**: 2 external days × 824, part of the 14 pilot preparation days) plus a few hours of PM time (**estimate**) | Stop before the main spend if the work the tool replaces leaves no realistic room for about 30 minutes per project each week, unless the CEO accepts the insurance argument |
| Pilot (months 1–4) | About 30,700 (including Gate 0) | Roll out, change or stop, using the pilot targets below |
| Roll-out (month 5) | About 11,600 more | Only if the pilot meets the targets |

Pilot gate cost: 24 external days (19,776) + legal review (3,000) + contingency on those (3,416) + about 60 internal hours (2,700, **estimate**) + training for pilot users (810, **estimate**) + four months of tools (1,016).

**Honest weakness:** the pilot gate holds about three quarters of the upfront cost, so stopping after the pilot still costs about EUR 30,700. Gate 0 tests the weakest assumption first: stopping there costs about EUR 1,650 plus a few hours of PM time (**estimate**). Slimming pilot support (14 external days) is the main way to lower the cost of finding out.

**Pilot targets that greenlight roll-out** (from [`timeline_estimate.md`](../cost_estimation/timeline_estimate.md), with the time target updated):

| Measure | Target |
|---|---|
| Time saved before review, measured against a pre-pilot baseline | ≥ 30 min per project each week |
| Recall on truly red projects | ≥ 0.9 |
| Precision on red flags | ≥ 0.6 |
| Coloured statuses with a verified source and quote | 100% |
| Statuses reviewed by a PM before reaching the CEO | 100% |

**Decision rule on time saved** (thresholds are **estimates**):

| Measured time saved per project each week | Decision |
|---|---|
| 30 minutes or more | Roll out |
| 20 to 30 minutes | Change before roll-out: lower the support contract, add other reports to the scope, or roll out only if the CEO accepts the insurance-value argument. Recalculate the business case. |
| Below 20 minutes | Stop |

## Insurance value: avoided EEG penalties (not included in ROI)

The product gives earlier warning. It does not make grid operators or authorities act faster, and it cannot remove external delays. An earlier warning only has value if the developer can act on it, for example by escalating to the grid operator or changing the build plan. Which legal options earlier warning opens up must be confirmed by a legal expert (**open check**).

Expected value per year = `(probability of a missed deadline without early warning − probability with early warning) × loss`.

Loss example from the decision log: 20 MW × EUR 50/kW = EUR 1,000,000, if the whole award is cancelled under [§ 55 EEG](https://www.gesetze-im-internet.de/eeg_2014/__55.html) (**estimate**; the rule must be confirmed for each real award and does not apply to stand-alone batteries).

| Reduction in probability per year | Expected value per year (EUR) |
|---|---|
| 0.5 percentage points | 5,000 |
| 1 percentage point | 10,000 |
| 2 percentage points | 20,000 |

These numbers are illustrations, not forecasts. Both probabilities are unknown and cannot be measured in an 8-week pilot. A reduction of about 1.3 percentage points per year on one such award would cover the yearly running cost on its own. That is a judgement for the CEO, not a saving we promise.

## Non-monetary value

These are not priced, and are not used to justify the investment:

- Every status links to its source passages, so the CEO can check a colour in one click.
- Rejected flags are logged with a comment, which gives an auditable record of how status decisions were made.
- Consistent rules across all projects, instead of each project manager's own judgement of "amber".

## Risk matrix

Likelihood (L) and impact (I) on a 1–5 scale (1 = very low, 5 = very high). Score = L × I. All ratings are **estimates** by the project team.

| ID | Category | Risk | L | I | Score | Mitigation | Owner |
|---|---|---|---|---|---|---|---|
| T1 | Technical | The AI misses a truly red project (false negative), and the CEO sees green | 3 | 5 | 15 | Rules in code, not in the prompt. Missing evidence returns `NO_EVIDENCE`, never green. Recall is the primary metric with a target of ≥ 0.9, checked on a held-out set that is never used for tuning. PM approval before the CEO sees it. | Tech lead |
| E1 | Ethical | Automation bias: PMs approve drafts without reading the sources | 4 | 4 | 16 | Show the quote next to every colour. Require a comment to approve a red status and to reject any status. Monthly sample audit of approvals by the PMO. Track median review time as a warning sign. | PMO lead |
| O1 | Operational | The time saving is smaller than assumed, so the business case fails | 3 | 4 | 12 | Measure a baseline before the pilot. Stage-gate with an explicit stop rule. Do not commit to roll-out cost before the pilot result. | Sponsor (CEO) |
| R1 | Regulatory | The EEG deadline rule is applied wrongly (start of the § 37e period is unclear, or a solar rule is used for a battery project) | 3 | 4 | 12 | Legal expert confirms the rule before real use. Rule type set per award in configuration, covered by unit tests. Synthetic data uses invented deadlines until then. | Legal / PMO |
| R2 | Regulatory | Personal data in correspondence (grid operator contacts, landowners) reaches the LLM provider | 3 | 4 | 12 | Presidio redaction before the LLM call. Data processing agreement with the provider and EU processing where available. DPIA before the pilot. Local embeddings, so document text is not sent out for indexing. | DPO |
| T2 | Technical | Retrieval misses the relevant letter, so the status is based on incomplete evidence | 3 | 4 | 12 | Tested on synthetic data (2026-12-02): local embeddings, a filter on grid operator correspondence and a local multilingual cross-encoder. With the filter, the decisive e-mail was among the documents sent to the LLM in 30 of 30 synthetic projects. Without the filter and without reranking, it was 10 of 30 with Chroma's English-only model and 29 of 30 with a multilingual model (`mvp/results/retrieval_check_synthetic.json`). The synthetic projects have only 2–3 grid operator e-mails each, and up to 4 documents are sent, so the filter makes a hit almost certain. Template letters do not predict real mailboxes, where a misfiled letter would be filtered out. The rules still check all documents, so a newer grid operator e-mail about commissioning that retrieval misses gives `NO_EVIDENCE`, not a colour. Planned: track the hit rate in the pilot. | Tech lead |
| O2 | Operational | Alert fatigue: too many false alarms, so users stop trusting the tool | 3 | 3 | 9 | Precision target ≥ 0.6. Rejection reasons are logged and reviewed monthly to adjust thresholds in code. | PMO lead |
| R3 | Regulatory | Works council co-determination (§ 87(1) no. 6 BetrVG) delays or blocks the pilot | 3 | 3 | 9 | Involve the works council during pilot preparation. Draft a works agreement that excludes performance evaluation of individuals. Allow 2–4 weeks in the plan. | HR |
| E2 | Ethical | The tool is later used to score individual project managers, which would move it towards [Annex III point 4](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3) of the EU AI Act | 2 | 4 | 8 | No person-level metrics in the product or dashboard. Purpose limitation written into the works agreement and the AI policy. Re-check the AI Act classification before any change of purpose. | CEO / DPO |
| T3 | Technical | The LLM model is deprecated or the provider has an outage. Any model can be deprecated: the [deprecated](https://developers.openai.com/api/docs/models/gpt-4o-mini) `gpt-4o-mini` has already been replaced. Current primary: `gpt-6-luna`; fallback: `gpt-5.4-mini` | 4 | 2 | 8 | Fallback model in configuration. Any model change must pass the evaluation set before release. Retries and a daily budget limit. | Tech lead |
| T4 | Technical | Prompt injection through inbound letters or emails changes the AI's output | 2 | 3 | 6 | The LLM only extracts facts; code sets the colour and checks that each quote exists in the source. PM approval. | Tech lead |
| O3 | Operational | Low adoption: documents are not filed where the tool reads them, or PMs keep the old process | 3 | 2 | 6 | Pilot with volunteer PMs. Train users (Art. 4). Track the share of projects with complete documents. | PMO lead |

The highest scores are E1 (automation bias) and T1 (missed red project). Both are addressed by the same design choice: a person approves every status, and every colour shows its evidence.

## Limitations

- The central value assumption (A7) is not measured, and the current reporting effort (A6) is an author's estimate based on own project management experience; to be validated by the pilot baseline. Every ROI figure here is conditional on it.
- The false alarm rate comes from synthetic data that the project team created, so it is partly circular.
- The internal labour cost is a national average, not the client's real cost for project managers.
- Legal, data protection and works council costs (A12) are rough estimates without a quote.
- Penalty avoidance is not quantified, because neither probability can be known without client history and a long pilot.
- Taxes, financing costs, price changes and integration with other client systems are not included.

## Changes since Round 1

| Item | Round 1 | Round 2 | Why |
|---|---|---|---|
| Internal labour cost | EUR 39.50 (Destatis, 2022) | EUR 45 (Destatis, 2025) | More recent source |
| Tableau licences | Not included | EUR 120 per month | Price now checked on the Tableau pricing page |
| Legal and data protection review | Not included | EUR 3,000 (estimate) | Needed before the pilot (DPIA, works agreement) |
| AI literacy training | Not included | EUR 2,025 | Art. 4 EU AI Act |
| LLM API budget | EUR 1.50 per month | EUR 25 per month | Primary `gpt-6-luna`, fallback `gpt-5.4-mini`. The measured cost on synthetic data is far below the budget, which allows for longer real documents and RAG context |
| Clock | From end of roll-out | From contract signature | That is when the client starts paying |
| Time saved (A7) | 30 min, estimate only | 20 min base, tied to current effort (A6: author's estimate based on own project management experience; to be validated by the pilot baseline) and cross-checked against public benchmarks; 30 min becomes the pilot target | Round 1 feedback on the evidence for reporting time |
| Avoided penalties | Separate section | Shown next to break-even as insurance value, still outside ROI | Round 1 feedback suggestion |
| Result, base | −45% / +11% (recalculated from Round 1 inputs), break-even about 30 months after roll-out | −78% / −42%, no break-even within 36 months (+2% and month 35 at the 30-minute pilot target) | Lower, better-grounded time saving, the cost items above and the more realistic clock |
