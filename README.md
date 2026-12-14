# Evidence-Based PMO

An AI assistant that helps the project management office (PMO) of a solar and battery storage developer check project status against evidence.

**The AI finds a date and quotes its source. Fixed rules in code set the status colour. A project manager reviews each status before it reaches the CEO.** If there is no valid evidence, no colour is assigned.

> **Status:** capstone completed (tag v1.0-capstone); development continues towards a pilot-ready state on public data. Working MVP (Round 2), built and tested on **synthetic** data. A project manager approves or rejects every status in the review app, and every decision is logged. The client is fictional, and all project documents are **synthetic**. Market data comes from a **real** public registry. Round 1 delivered the proof of concept (n8n and LangSmith). Final project for the IHK AI Manager exam, passed on 2026-12-11.

Course reviewers: the full deliverable list is in [Round 2 submission](#round-2-submission).

## One conflict the system catches (synthetic example)

Project Bramble (SYN2-02) is reported GREEN. Its planned commissioning date is 17 March 2027, and its EEG realisation deadline is 25 June 2027. On 26 November 2026 the grid operator writes (e-mail SYN2-02-MAIL-2):

> Ihr Termin am 17. März 2027 kann leider nicht gehalten werden. Die Inbetriebnahme wird auf den 15. Juli 2027 verschoben.

English translation: "Your date of 17 March 2027 cannot be kept. Commissioning is postponed to 15 July 2027."

The new date is 20 days after the deadline. The AI finds this date and quotes the sentence, code sets the evidence status to RED next to the reported GREEN, and a project manager approves or rejects that status before it reaches the CEO. Project, e-mail, names and dates are **synthetic**.

[![Project review page for Project Bramble: reported GREEN next to evidence RED with a buffer of -20 days, the German quote with its machine translation, the highlighted sentence in the grid operator e-mail, and the approve or reject form (synthetic data)](mvp/demo/review_bramble_synthetic.png)](mvp/demo/mvp_demo_synthetic.mp4)

[Watch the demo (3:16, synthetic data)](mvp/demo/mvp_demo_synthetic.mp4). The video has an AI voice (ElevenLabs) and English captions burned in; the captions are also in [mvp/demo/mvp_demo_synthetic.srt](mvp/demo/mvp_demo_synthetic.srt).

## The problem

A team may report a project as green while a letter from the grid operator already gives a later date. The CEO finds out late, and sees AI as a black box. This project shows the source and rule behind each status.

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

## Results so far

| Result | Data |
|---|---|
| 534 of 1,590 planned units (34%) have passed their planned date. This does not prove a delay, because registry entries may be out of date. | **Real** (MaStR, 2026-11-30) |
| MVP, held-out test split (20 projects, run once on 2026-12-02 with `gpt-6-luna`): red recall 1.0 (9 of 9 truly red projects), red precision 0.9. See the [MVP documentation](mvp/mvp_documentation.md#measured-results-synthetic-data). | **Synthetic** |
| Round 1: on 16 held-out cases, the AI and status rules found 7 of 7 truly red projects and raised 1 false alarm. | **Synthetic** |
| Round 1: an AI check costs about USD 0.00011 per project. | **Estimate** from measured token use on synthetic data |
| Based on reporting time alone, the base case (20 minutes saved per project each week) does not break even within 36 months: ROI is −42%. At the pilot target of 30 minutes, it breaks even in month 35, and ROI at 36 months is +2%. At 15 minutes, it never breaks even. Months are counted from contract signature. See the [ROI and risk assessment](docs/roi_risk_assessment.md). | **Estimate** |

The synthetic letters use only a few sentence patterns, so these results do not predict performance on real documents. A pilot is needed to test the product and its business value.

![Dashboard with real market data and synthetic project data](dashboard/dashboard_screenshot.png)

*Tableau dashboard for the CEO: market data from the MaStR registry is **real**; project data is **synthetic**. It is also on [Tableau Public](https://public.tableau.com/views/Evidence-BasedPMO/Evidence-BasedPMO).*

### Two cases from the held-out test

On 20 held-out synthetic projects (run once with `gpt-6-luna`), the system flagged 10 projects RED. 9 of them are truly red, and it missed none of the 9 truly red projects. Two cases show what the recall figure does not.

**The one false alarm: Project Mallow (SYN2-13).** The project is reported GREEN, with a planned date of 16 August 2027 and a deadline of 19 November 2027. On 26 November 2026 the grid operator writes (SYN2-13-MAIL-2): "Bitte planen Sie die Inbetriebsetzung der Anlage für den 04.12.2027; der bisherige Termin entfällt." English translation: "Please plan commissioning of the plant for 4 December 2027; the previous date no longer applies." That is 15 days after the deadline, so the documents support RED, and the system returned RED. In this scenario the grid operator later gave a corrected date by phone, so the true status is GREEN. The scenario (`off_channel_reply`) was built into the synthetic corpus on purpose: the phone call is in no document, so no system that reads documents can know about it. The project manager can, which is why a person approves every status before it reaches the CEO, and why a rejection is logged with a comment.

**The one rationale the judge rejected: Project Dune (SYN2-29).** The project is reported AMBER. The latest grid operator e-mail (SYN2-29-MAIL-2) says the case is under technical review and a connection date will follow in due course; it gives no commissioning date. The system returned NO EVIDENCE, which is the correct status. The LLM judge (`gpt-5.4-mini`) marked the rationale as not supported, the only one of 20. The rationale, read in the LangSmith trace, is: "Grid operator correspondence provides no commissioning date or offset; meter and site-visit dates do not qualify." The judge objected that "offset" is not in the documents and that "do not qualify" is an interpretation. Read by hand, the rationale is correct in substance: no e-mail gives a commissioning date, and the meter-document and site-visit dates it mentions are in the earlier e-mail SYN2-29-MAIL-1. Here the judge was too strict. On the dev split it erred the other way: it accepted the rationale for the no-evidence case SYN2-06, which cites no document. Two conclusions follow. A correct colour does not prove a correct explanation. And the judge is not a reliable check of explanations in either direction, so a separate check of no-evidence rationales is an item for the pilot.

These are template-based synthetic letters. The cases show how the workflow behaves, not how it performs on real e-mails.

## Limitations

- Every MVP result comes from template-based synthetic projects with few sentence patterns. Real e-mails are longer, messier and sometimes scanned. Only a pilot can show business value.
- The rules match words, not meaning. Other wording can slip through, so reviewers must check green statuses too.
- The date check was extended on 2026-12-06, after the held-out run, which was not repeated. A regression check without LLM calls shows no change on corpus v2.
- The LLM judge is lenient on the dev split (Cohen's kappa 0.0) and too strict on SYN2-29. Its scores are a signal only, not a quality gate, and do not replace human review.
- Redaction of personal data was tested only on synthetic text.
- EEG deadlines in the data are invented; the real rule per project needs legal confirmation.
- The ROI does not break even within 36 months in the base case (estimate).
- The EU AI Act and GDPR documents are working assessments; legal and DPO review are needed before a pilot.

The full list is in [Known limits and what a pilot must prove](mvp/mvp_documentation.md#known-limits-and-what-a-pilot-must-prove).

## Design decisions

- **Rules live in code, not in prompts.** The AI model extracts facts and drafts a rationale with citations; deterministic code calculates deadlines and sets the colour. ([Product and architecture](docs/DECISIONS.md#product-and-architecture))
- **No evidence, no colour.** Each status links to the source passages behind it; failed checks return NO EVIDENCE. ([Product and architecture](docs/DECISIONS.md#product-and-architecture))
- **A person decides.** The project manager approves or rejects each status, and each rejection is logged with a comment. ([Product and architecture](docs/DECISIONS.md#product-and-architecture))
- **Recall on red flags is the primary metric**, precision the second, and the held-out test set is never used to improve prompts. ([Data, dashboard and evaluation](docs/DECISIONS.md#data-dashboard-and-evaluation))
- **The system assesses projects, not people.** Scoring individual project managers is out of scope. ([Product and architecture](docs/DECISIONS.md#product-and-architecture))
- **ROI rests on measurable reporting time saved**, minus the time spent reviewing false alarms. Avoided penalties are a separate scenario, never a guaranteed saving. ([Business case and pilot](docs/DECISIONS.md#business-case-and-pilot))

All decisions and their reasons are in the [decision log](docs/DECISIONS.md).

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

## Round 2 submission

| Deliverable | File | Status |
|---|---|---|
| Use case definition | [use_case_definition.md](use_case_definition.md) | Done |
| POC export, documentation and screenshots | [n8n/workflow.json](n8n/workflow.json), [n8n/poc_documentation.md](n8n/poc_documentation.md), [n8n/screenshots/](n8n/screenshots/) | Done (Round 1 POC) |
| ROI and risk assessment | [docs/roi_risk_assessment.md](docs/roi_risk_assessment.md) | Done (figures are estimates unless sourced) |
| EU AI Act assessment | [docs/eu_ai_act_compliance.md](docs/eu_ai_act_compliance.md) | Done (working assessment; legal review needed before a pilot) |
| GDPR documentation | [docs/gdpr_documentation.md](docs/gdpr_documentation.md) | Done (working assessment; DPO review needed before a pilot) |
| Strategic plan | [docs/strategic_plan.md](docs/strategic_plan.md) | Done |
| Presentation | [presentation.pdf](presentation.pdf) | Done (IHK exam deck as presented on 2026-12-11: 10 talk slides + 4 backup slides, including the workflow and tools slide B0; demo video v3 with AI voice on slide 4) |
| Working MVP and documentation | [mvp/](mvp/), [mvp/mvp_documentation.md](mvp/mvp_documentation.md) | Done (tested on synthetic data) |
| MVP demo recording | [mvp/demo/mvp_demo_synthetic.mp4](mvp/demo/mvp_demo_synthetic.mp4) (3:16, AI voice narration, English captions burned in), [mvp/demo/README.md](mvp/demo/README.md) | Done (synthetic data). |
| Round 1 decision | [feedback/round1_decision.md](feedback/round1_decision.md) | Done |
| Round 1 materials | [research/](research/), [dashboard/](dashboard/), [n8n/](n8n/), [langsmith/](langsmith/), [cost_estimation/](cost_estimation/) | Done (Round 1) |
