# Evidence-Based PMO

An AI assistant that helps the project management office (PMO) of a solar and battery storage developer check project status against evidence.

**The AI finds a date and quotes its source. Fixed rules in code set the status colour. A project manager reviews each status before it reaches the CEO.** If there is no valid evidence, no colour is assigned.

> **Status:** working MVP (Round 2), built and tested on **synthetic** data. A project manager approves or rejects every status in the review app, and every decision is logged. The client is fictional, and all project documents are **synthetic**. Market data comes from a **real** public registry. Round 1 delivered the proof of concept (n8n and LangSmith).

## Round 2 submission

| Deliverable | File | Status |
|---|---|---|
| Use case definition | [use_case_definition.md](use_case_definition.md) | Done |
| POC export, documentation and screenshots | [n8n/workflow.json](n8n/workflow.json), [n8n/poc_documentation.md](n8n/poc_documentation.md), [n8n/screenshots/](n8n/screenshots/) | Done (Round 1 POC) |
| ROI and risk assessment | [docs/roi_risk_assessment.md](docs/roi_risk_assessment.md) | Done (figures are estimates unless sourced) |
| EU AI Act assessment | [docs/eu_ai_act_compliance.md](docs/eu_ai_act_compliance.md) | Done (working assessment; legal review needed before a pilot) |
| GDPR documentation | [docs/gdpr_documentation.md](docs/gdpr_documentation.md) | Done (working assessment; DPO review needed before a pilot) |
| Strategic plan | [docs/strategic_plan.md](docs/strategic_plan.md) | Done |
| Presentation | [presentation.pdf](presentation.pdf) | Done (11 slides + 3 backup slides; the demo video is played on slide 5) |
| Working MVP and documentation | [mvp/](mvp/), [mvp/mvp_documentation.md](mvp/mvp_documentation.md) | Done (tested on synthetic data) |
| MVP demo recording | [mvp/demo/mvp_demo_synthetic.mp4](mvp/demo/mvp_demo_synthetic.mp4) (3:53, English captions), [mvp/demo/README.md](mvp/demo/README.md) | Done (synthetic data). Narration voice: AI-generated with ElevenLabs (free plan, non-commercial use with attribution), model eleven_multilingual_v2, voice Daniel. |
| Round 1 decision | [feedback/round1_decision.md](feedback/round1_decision.md) | Done |
| Round 1 materials | [research/](research/), [dashboard/](dashboard/), [n8n/](n8n/), [langsmith/](langsmith/), [cost_estimation/](cost_estimation/) | Done (Round 1) |

![Dashboard with real market data and synthetic project data](dashboard/dashboard_screenshot.png)

## The problem

A team may report a project as green while a letter from the grid operator already gives a later date. The CEO finds out late, and sees AI as a black box. This project shows the source and rule behind each status.

## Results so far

| Result | Data |
|---|---|
| 534 of 1,590 planned units (34%) have passed their planned date. This does not prove a delay, because registry entries may be out of date. | **Real** (MaStR, 2026-11-30) |
| MVP, held-out test split (20 projects, run once on 2026-12-02 with `gpt-6-luna`): red recall 1.0 (9 of 9 truly red projects), red precision 0.9. See the [MVP documentation](mvp/mvp_documentation.md#measured-results-synthetic-data). | **Synthetic** |
| Round 1: on 16 held-out cases, the AI and status rules found 7 of 7 truly red projects and raised 1 false alarm. | **Synthetic** |
| Round 1: an AI check costs about USD 0.00011 per project. | **Estimate** from measured token use on synthetic data |
| Based on reporting time alone, the base case (20 minutes saved per project each week) does not break even within 36 months: ROI is −42%. At the pilot target of 30 minutes, it breaks even in month 35, and ROI at 36 months is +2%. At 15 minutes, it never breaks even. Months are counted from contract signature. See the [ROI and risk assessment](docs/roi_risk_assessment.md). | **Estimate** |

The synthetic letters use only a few sentence patterns, so these results do not predict performance on real documents. A pilot is needed to test the product and its business value.

## How it works

```mermaid
flowchart LR
    A[Project reports and letters] --> P[Personal data replaced with placeholders]
    P --> B[AI finds a date and quote]
    B --> C[Code checks the evidence]
    C --> D[Code sets the status]
    D --> E{Project manager approves or rejects}
    E -- approved --> F[CEO report]
```

The MVP runs every step. The workflow stops at the review, and only approved statuses reach the CEO report. See the [MVP documentation](mvp/mvp_documentation.md) for the architecture.

## Where to find each part

| Part | Files |
|---|---|
| Use case | [Use case definition](use_case_definition.md) |
| Research | [Sector research](research/sector_research.md), [opportunities and risks](research/opportunities_risks.md), [use cases](research/use_cases.md) |
| Data | [Data sources, labels and limits](data/README.md) |
| Dashboard | [Tableau Public](https://public.tableau.com/views/Evidence-BasedPMO/Evidence-BasedPMO), [Tableau workbook](dashboard/dashboard.twbx), [documentation](dashboard/dashboard_documentation.md) |
| MVP (Round 2) | [MVP documentation](mvp/mvp_documentation.md), [code](mvp/), [results](mvp/results/), [GDPR documentation](docs/gdpr_documentation.md), [EU AI Act assessment](docs/eu_ai_act_compliance.md) |
| n8n POC (Round 1) | [POC documentation](n8n/poc_documentation.md), [workflow](n8n/workflow.json), [documentation](n8n/workflow_documentation.md), [sample output](n8n/sample_output_synthetic.json) |
| LangSmith (Round 1) | [Evaluation, results and limits](langsmith/README.md) |
| Costs, ROI and timeline | [ROI and risk assessment](docs/roi_risk_assessment.md) (current), [Round 1 cost estimate](cost_estimation/cost_analysis.md), [timeline](cost_estimation/timeline_estimate.md), [strategic plan](docs/strategic_plan.md) |
| Project management | [Status](docs/STATUS.md), [decision log](docs/DECISIONS.md), [project rules](CLAUDE.md) |

## Try it

**MVP review app (Round 2).** Tested with Python 3.14. The full steps, including the spaCy models and the first model download (about 0.9 GB), are in the [MVP documentation](mvp/mvp_documentation.md#install-and-run-from-a-fresh-clone).

1. Offline, without an API key: `pip install -r requirements.txt`, install the two spaCy models as documented, copy `.env.example` to `.env`, set `PMO_LLM_BACKEND=offline`, then run `streamlit run mvp/app.py`. Text patterns replace the AI, and a banner says so; everything else is the real workflow, including the approval step.
2. Live: add `OPENAI_API_KEY` to `.env` and leave `PMO_LLM_BACKEND` empty. The app then uses `gpt-6-luna`, with `gpt-5.4-mini` as fallback, and makes paid API calls.

**Dashboard:** view it on [Tableau Public](https://public.tableau.com/views/Evidence-BasedPMO/Evidence-BasedPMO) without installing anything, or open `dashboard/dashboard.twbx` in Tableau. It was tested in Tableau Public 2026.3, and the data is included.

**n8n workflow (Round 1):** follow the [setup steps](n8n/workflow_documentation.md#run-the-workflow). You need n8n and an OpenAI API key.

**LangSmith evaluation (Round 1):** this project was tested with Python 3.14. You need OpenAI and LangSmith API keys.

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
