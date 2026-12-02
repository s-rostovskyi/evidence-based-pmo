# Decision log

Dates use the format YYYY-MM-DD. Figures without a linked source are marked "estimate". Legal points are working assumptions for a concept project, not legal advice. [STATUS.md](STATUS.md) lists the checks that are still open.

## Scope and positioning

| Date | Decision | Why |
|---|---|---|
| 2026-11-29 | Sector: solar and battery storage project development in Germany. | Grid connection delays are a documented problem in this sector ([DUH/Germanwatch](https://www.duh.de/presse/pressemitteilungen/pressemitteilung/verzoegerungen-beim-netzanschluss-blockieren-in-deutschland-investitionen-von-ueber-45-milliarden-euro/), [pv magazine survey](https://www.pv-magazine.de/2025/09/11/umfrage-photovoltaik-und-speicherprojektierer-frustriert-von-netzbetreibern/)). A public registry covers the sector, and missed deadlines can have a financial cost. |
| 2026-11-29 | Client profile: a fictional Berlin developer and EPC contractor in the medium-sized band (50–250 employees), with about 120–150 employees (estimate), 25–40 parallel projects (estimate) and English as its working language (assumption). | A portfolio of this size needs consolidated reporting, and the profile sets a clear scope for the solution. |
| 2026-11-29 | Use case: draft portfolio RAG statuses linked to evidence, and flag projects at risk of missing EEG realisation deadlines. A project manager approves the output before it reaches the CEO. | Project information is spread across reports, correspondence and plans. Evidence links and human approval address the concern that AI is a black box. |
| 2026-11-29 | Keep Round 1 to one sector. Treat clinical research and fibre roll-out as possible later markets. | The engine could work in other sectors, but a second one now would reduce focus. |
| 2026-11-30 | Product name: Evidence-Based PMO. Repository name: `evidence-based-pmo`. | The name states the core principle and is not tied to one sector. Searches on 2026-11-30 found no GitHub repository or product with this name. |
| 2026-11-30 | Do not use "Glass Box PMO" as the product name. "Glass box" may still be used as a metaphor. | [GLASSBOX](https://trademarkdir.com/trademark/glassbox-79423739) is a registered software trademark, and [another Glassbox company](https://crunchbase.com/organization/the-glassbox) works in a related area. |
| 2026-12-01 | Keep the sector, client profile and use case for Round 2. See the [Round 1 decision](../feedback/round1_decision.md). | The feedback points to changes in evidence, the dashboard and test data, not to a different use case. |

## Product and architecture

| Date | Decision | Why |
|---|---|---|
| 2026-11-29 | Deterministic code calculates deadlines and sets RAG colours. The LLM only extracts facts and drafts a rationale with citations. | Colours stay reproducible and explainable. Unit tests can check the rules, and LangSmith evaluations can check the LLM output. |
| 2026-11-29 | Base the EEG deadline rule on the 24-month realisation period for first-segment solar awards ([§ 37e EEG](https://www.gesetze-im-internet.de/eeg_2014/__37e.html)), with amber and red thresholds set in code. | A fixed legal period belongs in testable code. Which projects the rule covers and when the period starts must be confirmed before implementation. |
| 2026-11-29 | Require project manager approval and log each rejection with a comment. | A person stays responsible for the decision, and the log shows how often flags are wrong. |
| 2026-11-29 | Assess projects, not people. Scoring individual project managers is out of scope. | The product is not intended to monitor or evaluate workers, which is the concern of [Annex III](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3), point 4 of the EU AI Act. |
| 2026-11-29 | Use n8n for the proof of concept: a weekly trigger reads reports from Drive, an LLM drafts a status with citations, and the workflow writes to a Google Sheet and sends an alert. Include retries and an error workflow. | This shows the use case end to end before the MVP is built. |
| 2026-11-29 | Use LangSmith for traces (input, output, latency and cost) and evaluation datasets. | Reviewers can inspect each AI call. The measured cost and latency can feed the cost estimate. |
| 2026-11-29 | Build the MVP with LangGraph and Streamlit, RAG with a reranker over correspondence, a human approval step and Presidio for personal data. | The workflow needs explicit states, retrieved evidence, human approval and data minimisation. LangGraph and Streamlit are familiar tools, which lowers delivery risk. |
| 2026-11-29 | Keep a scikit-learn delay model and Whisper transcription optional and outside Round 1. | Neither is needed to show the core capability. |
| 2026-11-29 | Treat the energy footprint of the AI system as an optional topic. | It is relevant to an energy client but not needed for the core capability. |
| 2026-11-30 | In the n8n POC, read synthetic documents from the public repository and prepare results and alert drafts in n8n. Leave Google Drive, Google Sheets, alert sending and a separate error workflow for later. This replaces the broader POC scope from 2026-11-29. | The core process can be run without Google account access. Failed AI calls are retried and then return `NO_EVIDENCE`. |
| 2026-11-30 | The LLM returns a date or number of days with an exact quote. Code checks both and does the date calculation. Failed checks return `NO_EVIDENCE`. | This applies the "no evidence, no colour" rule and keeps date calculations out of the LLM. |
| 2026-11-30 | Use invented deadlines in the synthetic data, not a legal EEG calculation. | § 37e EEG does not state when the 24-month period starts, so the legal rule needs expert confirmation. |
| 2026-11-30 | Use `gpt-4o-mini` for the POC only, and replace it before the pilot. | It supports the required response format at low cost, but OpenAI lists it as [deprecated](https://developers.openai.com/api/docs/models/gpt-4o-mini). |
| 2026-12-01 | Use an n8n credential for the OpenAI API key. Publish the workflow without credential details or instance metadata, and keep saving of production execution data turned off. | Workflow nodes no longer need access to environment variables. Account details stay out of the public repository, and n8n stores less data. |
| 2026-12-01 | In the MVP, code accepts evidence only from grid operator correspondence. Quotes must match word for word and cannot start or end inside a word or number. Only three date formats are accepted. If any check fails, the result is `NO_EVIDENCE`. The English translation is for display only. | A quote from the injection e-mail cannot set a colour while it is classified as external e-mail. The draft also accepted "4. Oktober 2027" when the source said "14. Oktober 2027". |
| 2026-12-01 | A quoted sentence must link the date or number of days to commissioning or grid connection. If another grid operator e-mail from the same day or later mentions either topic, or such an e-mail has no valid date, the result is `NO_EVIDENCE`. The rules need all redacted project documents. | Before this change, a site visit date could show a red project as green, and a replaced e-mail could set the colour. This may send more projects to the project manager for review, but that is safer than showing a wrong green. |
| 2026-12-01 | Call the LLM only in `mvp/llm.py`. Use up to three attempts for temporary errors, a circuit breaker for each model, an optional fallback model and a daily budget. If every attempt fails, return "LLM unavailable", which gives `NO_EVIDENCE`. Models without a listed price are rejected at startup. | Failures and costs are handled in one place, and an error can never set a colour. |
| 2026-12-01 | Set the model and temperature in environment variables. `PMO_TEMPERATURE=none` leaves the parameter out. Offline mode must be turned on explicitly and is only for tests and for running the UI without a key. | Some models reject the temperature parameter. A missing key must not silently replace the AI with text patterns. |
| 2026-12-01 | The LangGraph workflow stops until a reviewer decides. A comment is required to reject any status and to approve a RED one. The workflow and the database both check this. There is one run per project and UTC day, and a recorded decision is never replaced. | This reduces automation bias (risk E1) and keeps each decision traceable. |
| 2026-12-01 | Mark every decision record and export row with `ai_generated`, `model` and `run_id`. `ai_generated` is always true for the draft fields, even if no AI model was used. The `model` field shows when that happens. | This is the planned precaution for Art. 50(2) of the EU AI Act. |
| 2026-12-01 | Measure review time from when the draft is first opened. If the opening time is missing, the review time is 0 seconds. Do not group or count decisions by reviewer. | Waiting time must not hide very quick approvals. The system assesses projects, not people. |
| 2026-12-01 | Do not save original documents in checkpoints. All steps after `redact_pii` use its output. Until redaction is added, accept only synthetic data. | Less personal data is stored, and real documents cannot reach the LLM without redaction. |
| 2026-12-01 | Put approved RED and AMBER statuses in the "At risk" section of the report, `NO_EVIDENCE` in "No evidence" and GREEN in "On track". Rejected drafts stay in the log and export, but have no report section. | The CEO can see missing evidence as its own finding, and only approved statuses reach the report. |
| 2026-12-02 | Send documents to the LLM sorted by date, oldest first, with grid operator e-mails last. Add to the prompt: "Each document has a date. If grid operator messages give different dates, use the message with the latest date field, even if the wording is the same. A message that says it replaces an earlier one always overrides it." Tuned on dev only; the test split was not used. | In the dev run with `gpt-4o-mini`, SYN2-05 cited an older e-mail instead of the newer one that replaced it. Both used the same wording, and the documents were in random order. The rules returned `NO_EVIDENCE`, so no wrong colour was shown. |
| 2026-12-02 | Add `PMO_PROJECT_SPLIT` (`dev`, `test` or empty for all). It limits the app and the workflow to one split of the synthetic data. The split field is used only to choose the projects and is not passed on. | Running the app with the real model on dev only keeps the held-out test projects out of prompt work. Reference answers stay out of the workflow. |
| 2026-12-02 | In the app and the CEO report, use only the latest run for each project. An older approval is not shown if a newer draft is pending or rejected. | A status that has been replaced must not reach the CEO as current. |
| 2026-12-02 | Replace an open draft if the LLM was unavailable, or if it was made in offline mode and the app now uses the LLM. A decision applies only to the draft that the reviewer saw. | A short outage must not block a project for a day, and nobody can approve a draft they have not seen. |
| 2026-12-02 | If the LLM was unavailable, the CEO report says that the documents were not checked, and not that the grid operator gave no date. | The rules return the same message in both cases, so only the model field shows the difference. |
| 2026-12-02 | Show status chips as escaped HTML, with black or white text chosen for contrast. Run the app on localhost only, hide error details and turn off the tables' built-in data export. | Streamlit's table put white text on amber chips, which was hard to read. The app has no sign-in, and its CSV download protects against spreadsheet formulas. |

## Data, dashboard and evaluation

| Date | Decision | Why |
|---|---|---|
| 2026-11-29 | Use the MaStR registry as the main public dataset and access it with [`open-mastr`](https://open-mastr.readthedocs.io/en/latest/dataset/). BNetzA tender results are a possible addition. | MaStR contains real project statuses. `open-mastr` downloads and cleans the data and translates table and column names into English. The data licence is DL-DE-BY-2.0, so attribution is required. |
| 2026-11-29 | Limit MaStR data to storage and to solar above 1 MW (scope threshold). | This keeps the dataset manageable and focused on the client's market. |
| 2026-11-29 | Create 20–30 synthetic projects (estimate) with weekly reports, correspondence and milestones. Include "watermelon" projects, which are reported green but are actually red. | Public data has no internal project reports. Known hidden problems provide ground truth for evaluation. |
| 2026-11-29 | Build the dashboard in Tableau with 5–7 metrics for the CEO. | Tableau is an accepted format, and a short set of metrics keeps the dashboard focused on decisions. |
| 2026-11-29 | Use recall on red flags as the primary metric and precision as the second. Starting pilot targets: recall ≥ 0.9 and precision ≥ 0.6 (estimate, to be calibrated on synthetic data). | A missed delay is assumed to cost more than a false alarm. Setting targets before the pilot makes its result easier to judge. |
| 2026-11-29 | Keep a held-out test set that is never used to improve prompts. Calibrate any LLM judge and report statistics with the results. | This avoids tuning to the test set and relying on an unchecked AI judge. |
| 2026-11-29 | State that the synthetic evaluation is partly circular. | It shows that the pipeline works. Only a pilot can show business value. |
| 2026-11-29 | Show two similar flags in the demo. The project manager confirms and escalates one, then rejects the other because the reply arrived through a different channel. | This shows the benefit, the cost of a false alarm and the role of human review. |
| 2026-11-30 | Use the public MaStR web interface for the Round 1 extract instead of the planned `open-mastr` download. Keep only the fields needed. | All 1,590 selected units include a planned commissioning date, so the full download is not needed. The interface may change, so the extract is saved with its snapshot date. |
| 2026-11-30 | Do not treat a passed MaStR date as proof of a delay. | The registry entry may be out of date. |
| 2026-11-30 | Use the LangSmith EU endpoint by default. | The project's LangSmith workspace is in the EU region. This does not control where the LLM provider processes data. |
| 2026-12-01 | Create a separate synthetic corpus (v2) for the MVP and keep the v1 files unchanged. Use 10 dev and 20 held-out test projects, with different wording in the decisive sentences. Include documents in German and English. See the [data documentation](../data/README.md). | The n8n POC and the Round 1 LangSmith results depend on v1. The MVP needs harder tests, but template text is still easier than real correspondence. |
| 2026-12-01 | Show five charts on the CEO dashboard and move market size to the documentation. Limit the state chart to Brandenburg, Mecklenburg-Vorpommern, Sachsen-Anhalt and Sachsen (assumption). | Fewer charts keep the dashboard focused on decisions. The state chart covers the fictional client's assumed regions, but it shows market data, not the client's portfolio. |
| 2026-12-01 | Reserve grey on the dashboard for NO_EVIDENCE only; show false alarms in chart 4 in blue (#2B95FF) and add a status legend in bar order below chart 3. | Grey meant two different things in charts 3 and 4, and status was readable only by colour, which fails for red-green colour blindness. Status labels were tested, but "NO EVIDENCE 2" did not fit its bar. |

## Business case and pilot

| Date | Decision | Why |
|---|---|---|
| 2026-11-29 | Base ROI on measurable reporting time saved by project managers and the PMO. Count the time spent reviewing false alarms as a cost. | A pilot can measure both, and the result does not depend on avoiding rare events. |
| 2026-11-29 | Model avoided penalties and lost awards separately, in conservative, base and optimistic scenarios: `(probability of a missed deadline without early warning − probability with early warning) × loss`. | The product can give earlier warning, but it cannot remove external delays. Both probabilities must be stated as assumptions and tested in the pilot. |
| 2026-11-29 | For the penalty scenario, use EUR 50/kW, or EUR 25/kW for bidders with the reduced security under § 37a ([§ 55 EEG](https://www.gesetze-im-internet.de/eeg_2014/__55.html)). Example: 20 MW × EUR 50/kW = about EUR 1 million (estimate). **Clarified on 2026-11-30:** for first-segment solar, the penalty applies when more than 5% of an award's bid volume is cancelled, and is based on the cancelled volume. The example assumes that all 20 MW are cancelled. | This shows the possible scale of the loss. The rule must be confirmed for each real project and must not be applied to stand-alone batteries. |
| 2026-11-29 | Report ROI over 12 and 36 months, with break-even, total cost of ownership and a risk matrix of at least six risks. | Decision-makers need to see costs, timing and risks as well as benefits. |
| 2026-11-29 | Pilot on 5–8 projects (estimate) before a wider roll-out. | A limited pilot can test the assumptions at lower risk. |
| 2026-11-30 | Count ROI from contract signature, with a pilot ramp (19% of benefit) and a roll-out ramp (50%). Keep the go-live view for comparison. See the [ROI and risk assessment](roi_risk_assessment.md). | The client starts paying at signature, so this is the honest clock. |
| 2026-11-30 | Update internal labour cost to EUR 45 per hour (Destatis, 2025) and add Tableau licences, an external legal and data protection review (estimate) and Art. 4 AI literacy training (estimate) to the costs. | Newer source, and costs that the Round 1 estimate left out. |
| 2026-11-30 | Keep external support at one day per month in the base case. Show half a day from month 13 only as a scenario. | Lower support is plausible once the system is stable, but it has not been measured. |
| 2026-11-30 | Cross-check the time-saved assumption against public vendor benchmarks, and show avoided EEG penalties as insurance value next to break-even, outside the ROI. | Round 1 feedback asked for stronger evidence on reporting time and suggested showing penalties beside the break-even without mixing the two. |
| 2026-12-01 | Use 20 minutes saved per project each week as the base case (estimate) and 30 minutes as the pilot target. See the [ROI and risk assessment](roi_risk_assessment.md). | At 20 minutes, the project does not break even within 36 months. At 30 minutes, it breaks even in month 35 (estimates). The pilot must measure the time saved before any roll-out. |

## Compliance

| Date | Decision | Why |
|---|---|---|
| 2026-11-29 | Use minimal risk plus Art. 4 (AI literacy) as the working EU AI Act classification. Document the checks against [Annex III](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3), points 2 and 4. | The product reports on a project portfolio. It is not a safety component of [critical infrastructure](https://ai-act-service-desk.ec.europa.eu/en/critical-infrastructure) and does not evaluate [workers](https://ai-act-service-desk.ec.europa.eu/en/ai-act/recital-57). |
| 2026-11-29 | Where a works council exists, plan a works agreement (Betriebsvereinbarung) before the pilot. | Co-determination under § 87(1) no. 6 BetrVG can apply when a tool is capable of monitoring workers, even if that is not the employer's intention ([Taylor Wessing](https://www.taylorwessing.com/de/insights-and-events/insights/2026/06/ki-als-arbeitsmittel-warum-die-mitbestimmung-frueh-mitdenken), [CMS](https://cms.law/de/deu/legal-updates/die-arbeitsrechtliche-dimension-der-ki-transformation)). |
| 2026-11-29 | Prepare a DPIA covering employee names, contacts at grid operators and authorities, and landowner data. Use data minimisation, a data processing agreement (DPA) with the LLM provider and EU hosting where possible. | Reports, correspondence and lease documents may contain personal data in a real deployment. |
| 2026-12-01 | Keep the minimal-risk working classification with Art. 4 measures, and plan Art. 50(2) marking as a precaution. See the [EU AI Act assessment](eu_ai_act_compliance.md). | The assessment covers the planned MVP and its intended purpose. A lawyer must review it before a pilot with real data. |

## Alternatives considered

All of these options were reviewed and not selected on 2026-11-29.

| Date | Decision | Why |
|---|---|---|
| 2026-11-29 | Not selected: clinical research. | It has strong public data on planned and actual dates, but needs more specialist knowledge and is less specific to Germany. It remains a possible later market. |
| 2026-11-29 | Not selected: EV charging infrastructure. | It has a similar problem and an open registry, but the case for it is weaker. |
| 2026-11-29 | Not selected: fibre roll-out. | Open data appears to cover network availability but not project dates (assumption). It remains a possible later market. |
| 2026-11-29 | Not selected: EU research projects (CORDIS). | The public data does not include actual delays. |
| 2026-11-29 | Not selected: defence. | Little public data is available, and the sector raises ethical questions. The EU AI Act also excludes systems used only for military purposes ([Art. 2(3)](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2)). |
| 2026-11-29 | Not selected: the same use case in IT services. | It is less distinctive than the energy use case. |
| 2026-11-29 | Not selected: Cyber Resilience Act reporting for machinery manufacturers. | This was the strongest alternative, with a clear legal trigger. However, it needs product security expertise, and deterministic code can already match known vulnerabilities to SBOMs. |
| 2026-11-29 | Not selected: automotive software release review based on NHTSA reports. | It would use US data for a German client. Its value depends on comparisons between cases that often do not apply, and its ROI case is weak. |

## Repository

| Date | Decision | Why |
|---|---|---|
| 2026-11-30 | Keep secrets and local working material out of version control. `.env.example` lists variable names with empty values only. | The repository is public, and anything pushed to it may remain accessible even if it is later deleted. |
| 2026-11-30 | Write all files in English, use only public or synthetic data, and give every figure a source or mark it "estimate". | Readers can check the claims and see where the data comes from. |
| 2026-11-30 | Review and approve the exact file list before every commit. | This reduces the risk of publishing sensitive or unfinished files. |
