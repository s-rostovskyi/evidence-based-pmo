# Evidence-Based PMO

An AI assistant that helps the project management office (PMO) of a solar and battery storage developer check project status against evidence.

**The AI finds a date and quotes its source. Fixed rules in code set the status colour. A project manager reviews each status before it reaches the CEO.** If there is no valid evidence, no colour is assigned.

> **Status:** proof of concept (POC). The client is fictional, and all project documents are **synthetic**. Market data comes from a **real** public registry. Results are marked as pending approval; the approval screen and decision log are planned for the MVP.

![Dashboard with real market data and synthetic project data](dashboard/dashboard_screenshot.png)

## The problem

A team may report a project as green while a letter from the grid operator already gives a later date. The CEO finds out late, and sees AI as a black box. This project shows the source and rule behind each status.

## Results so far

| Result | Data |
|---|---|
| 534 of 1,590 planned units (34%) have passed their planned date. This does not prove a delay, because registry entries may be out of date. | **Real** (MaStR, 2026-11-30) |
| On 16 held-out cases, the AI and status rules found 7 of 7 truly red projects and raised 1 false alarm. | **Synthetic** |
| An AI check costs about USD 0.00011 per project. | **Estimate** from measured token use on synthetic data |
| Based on reporting time alone, the base case (20 minutes saved per project each week) does not break even within 36 months: ROI is −42%. At the pilot target of 30 minutes, it breaks even in month 35, and ROI at 36 months is +2%. At 15 minutes, it never breaks even. Months are counted from contract signature. See the [ROI and risk assessment](docs/roi_risk_assessment.md). | **Estimate** |

The synthetic letters use only a few sentence patterns, so these results do not predict performance on real documents. A pilot is needed to test the product and its business value.

## How it works

```mermaid
flowchart LR
    A[Project reports and letters] --> B[AI finds a date and quote]
    B --> C[Code checks the evidence]
    C --> D[Code sets the status]
    D --> E[Project manager reviews it]
    E -. planned .-> F[CEO]
```

The POC covers the steps up to a status marked as pending approval. The review step and report to the CEO are not built yet.

## Where to find each part

| Part | Files |
|---|---|
| Research | [Sector research](research/sector_research.md), [opportunities and risks](research/opportunities_risks.md), [use cases](research/use_cases.md) |
| Data | [Data sources, labels and limits](data/README.md) |
| Dashboard | [Tableau Public](https://public.tableau.com/views/Evidence-BasedPMO/Evidence-BasedPMO), [Tableau workbook](dashboard/dashboard.twbx), [documentation](dashboard/dashboard_documentation.md) |
| n8n POC | [Workflow](n8n/workflow.json), [documentation](n8n/workflow_documentation.md), [sample output](n8n/sample_output_synthetic.json) |
| LangSmith | [Evaluation, results and limits](langsmith/README.md) |
| Costs, ROI and timeline | [ROI and risk assessment](docs/roi_risk_assessment.md) (current), [Round 1 cost estimate](cost_estimation/cost_analysis.md), [timeline](cost_estimation/timeline_estimate.md), [strategic plan](docs/strategic_plan.md) |
| Project management | [Status](docs/STATUS.md), [decision log](docs/DECISIONS.md), [project rules](CLAUDE.md) |

## Try it

**Dashboard:** view it on [Tableau Public](https://public.tableau.com/views/Evidence-BasedPMO/Evidence-BasedPMO) without installing anything, or open `dashboard/dashboard.twbx` in Tableau. It was tested in Tableau Public 2026.3, and the data is included.

**n8n workflow:** follow the [setup steps](n8n/workflow_documentation.md#run-the-workflow). You need n8n and an OpenAI API key.

**LangSmith evaluation:** this project was tested with Python 3.14. You need OpenAI and LangSmith API keys.

1. Run `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` and add your keys. The script uses LangSmith's EU endpoint by default. For another region, set `LANGSMITH_ENDPOINT`.
3. Run `python langsmith/run_evaluation.py dev`.

Running the workflow or evaluation makes paid API calls. Never commit `.env`.

## Data and compliance

- All data is labelled **real**, **synthetic** or **estimate**. No client data is used.
- The system assesses projects, not people.
- The working EU AI Act classification is minimal risk. This is not legal advice, and it must be checked before real use.
- Before real documents are used, data protection measures must be in place and deadlines must be confirmed by a qualified person.

Market data: Marktstammdatenregister, Bundesnetzagentur, [DL-DE-BY-2.0](https://www.govdata.de/dl-de/by-2-0). The data was filtered and edited; see the [data documentation](data/README.md).
