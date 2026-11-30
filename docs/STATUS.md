# Project status

**Last updated:** 2026-11-30

**Current milestone:** Round 1, due 2026-11-30 before 18:00

**Summary:** The project scope and main design decisions are documented. Work on the Round 1 deliverables has not started.

## Done

- Chose the sector, client profile, use case and product name.
- Recorded design decisions and alternatives in [DECISIONS.md](DECISIONS.md).
- Added `.gitignore` and confirmed that it covers local secrets and working material.
- Added `.env.example` with variable names only.
- Added project rules in [CLAUDE.md](../CLAUDE.md).

These files have not been committed yet.

## Next

### Round 1

- [ ] Check which MaStR date fields are available (see the first open check below), then prepare the filtered data.
- [ ] Create the synthetic project data. Label all data in `data/` as real, synthetic or estimate.
- [ ] Write `research/sector_research.md` with the sector, company size, and problem, including figures and sources.
- [ ] Write `research/opportunities_risks.md`.
- [ ] Write `research/use_cases.md` with 2–3 use cases and why they suit the company size.
- [ ] Build the Tableau dashboard (`dashboard/dashboard.twbx`) with 5–7 metrics for the CEO. Add a Tableau Public link or screenshots if possible.
- [ ] Write `dashboard/dashboard_documentation.md`, covering the data, each metric and the key insight.
- [ ] Build and test one n8n workflow. Export it to `n8n/workflow.json` and check the export for secrets.
- [ ] Write `n8n/workflow_documentation.md` and explain each node.
- [ ] Add a small test dataset to `langsmith/`, with trace screenshots showing input, output, time and cost.
- [ ] Write `cost_estimation/cost_analysis.md` with assumptions and sources.
- [ ] Write `cost_estimation/timeline_estimate.md`, covering the prototype, pilot and roll-out.
- [ ] Add `requirements.txt` and expand `README.md` with a guide to the repository.
- [ ] Review the file list, get approval, then commit and push.
- [ ] Confirm that the repository is public and complete the submission record.

### After the Round 1 review

- [ ] Write `feedback/round1_decision.md`.
- [ ] Set the Round 2 scope: MVP, ROI and risk, compliance, and deployment plan.

## Blockers

There are no confirmed blockers. The main risk is the limited time before the Round 1 deadline.

## Open checks

| Check | Why it matters |
|---|---|
| Does MaStR include a planned commissioning date for projects with the status "In Planung"? | If it does not, the dashboard can show the real project pipeline but not real delays against plan. Any schedule delay data must then be synthetic and labelled. |
| How large is the filtered MaStR extract, and how is it structured? | This affects preparation time and whether the data is small enough for the repository. |
| Does § 55 EEG (EUR 50/kW or EUR 25/kW) apply to the chosen project type? See the [legal text](https://www.gesetze-im-internet.de/eeg_2014/__55.html). | The answer is needed before the penalty scenario is used. |
| Which projects does the 24-month period cover, and which event starts it? See [§ 37e EEG](https://www.gesetze-im-internet.de/eeg_2014/__37e.html). | The deadline rule depends on the correct scope and start date. |
| Can the figure that 72% of project professionals spend half a day or more each month on manual reporting be traced to Wellingtone's 2026 report? It currently comes from a [secondary source](https://www.usecarly.com/blog/project-management-statistics/). | Cite the original report if possible. Otherwise, state clearly that the source is secondary. |
| Does the EU AI Act assessment match the current consolidated text, including Art. 4? | Confirm this before preparing the Round 2 compliance documents. |
