# GDPR documentation

**Status:** draft for Round 2, 2026-12-02. This is a concept project. Everything here is a working assessment prepared for a pilot, not legal advice. A data protection officer (DPO) or lawyer must review it before any real data is processed.

Updated 2026-12-05: flow F11 (read-only MCP server).

Updated 2026-12-07: pilot ingestion through Microsoft Graph (F1) and sign-in through Entra ID.

**Scope:** the Evidence-Based PMO MVP (`mvp/`) and the pilot that would follow it at the fictional client, a Berlin solar and battery storage developer. The Round 1 n8n POC is covered where it differs.

**Data used today:** synthetic and public only. The MVP refuses any project whose `data_label` is not `synthetic` (`redact_pii` step in `mvp/graph.py`). This guard stays in place now that redaction is built, until redaction has been checked on pilot data. The synthetic documents contain invented names, e-mail addresses and phone numbers on purpose, so that the personal data controls can be tested.

**Labels used in this document:** "verified" means the point was checked against the linked source on 2026-12-02, unless another date is given. "Assumption" means it is reasoned but not checked. "Open" means it must be answered before the pilot.

Related documents: [EU AI Act assessment](eu_ai_act_compliance.md), [ROI and risk assessment](roi_risk_assessment.md) (risk R2), [decision log](DECISIONS.md).

---

## 1. Summary

| Question | Answer |
|---|---|
| Does the system process personal data? | In a real deployment, yes. Names and contact details of grid operator and authority staff, the client's own employees and, in some documents, landowners. No special categories (Art. 9) are expected. |
| Who is the controller? | The client company. OpenAI and LangChain (LangSmith) act as processors. |
| Legal basis | Art. 6(1)(f) GDPR (legitimate interests) for third-party contacts. Art. 6(1)(b) and (f) for employee data, not § 26(1) BDSG (see section 5). |
| Is a DPIA required? | Probably not strictly required, but recommended and drafted here (section 6), because the system uses new technology and logs which employee approved which status. |
| Automated decisions (Art. 22)? | No. A project manager approves or rejects every status, and the status concerns a project, not a person. |
| Main transfer | Up to four pseudonymised documents per project (the grid operator e-mails chosen by retrieval) to OpenAI through the API. OpenAI Ireland Ltd is the contracting party for EEA customers; onward transfers rely on SCCs or an adequacy decision. |
| Main control | Presidio pseudonymisation before every LLM call, retrieval that sends only the relevant documents, and no LangSmith tracing of raw documents. |
| Biggest open points | EU data residency for the chosen OpenAI model, a transfer impact assessment, LangSmith's product-improvement opt-out, a works agreement, and whether an MCP client may be used with real data (F11). |

---

## 2. Roles and parties

| Party | Role | Basis | Notes |
|---|---|---|---|
| Client (developer and EPC contractor) | Controller | Decides purpose and means | Keeps the record of processing (Art. 30) and answers data subject requests. |
| PMO and project managers | Users inside the controller | Employment | Approve or reject each status. |
| OpenAI Ireland Ltd | Processor | [OpenAI DPA](https://openai.com/policies/data-processing-addendum/) (verified: updated 1 Dec 2025, effective 1 Jan 2026; OpenAI Ireland Ltd is the party for EEA and Swiss customers) | Receives pseudonymised excerpts and returns extracted evidence. Sub-processors are listed at platform.openai.com/subprocessors. |
| LangChain (LangSmith) | Processor | [LangChain standard DPA](https://www.langchain.com/standard-dpa) (verified: SCCs Module 2, Irish law) | Stores traces and evaluation datasets. LangChain has no EU contracting entity ([regions FAQ](https://docs.langchain.com/langsmith/regions-faq), verified). |
| Tableau (Salesforce) | Processor, pilot only | Salesforce DPA (open) | The dashboard reads the decision log export. Tableau **Public** is used only for synthetic data and must never receive real data, because it is public. |
| Model provider of the MCP client (for example Anthropic for Claude Desktop) | Processor, only if the client uses a business plan; out of scope for the pilot until assessed (open) | For Anthropic business plans (Team, Enterprise, API): Commercial Terms, which incorporate the Anthropic DPA by reference; contracting party for EEA customers is Anthropic Ireland, Limited (verified 2026-12-05, [see section 8](#8-third-party-and-cross-border-transfers)) | Receives every tool answer of the MCP server as part of the chat. A consumer plan (Free, Pro, Max) is not a processor relationship and must not be used with client data. |
| GitHub | Not a processor of client data | n/a | The repository is public and holds only synthetic and public data. |
| Grid operators, authorities, landowners | Data subjects, not recipients | n/a | Their staff appear in correspondence. The system does not send anything to them. |

---

## 3. Personal data and data subjects

| Category | Data subjects | Where it appears | Needed for the status? |
|---|---|---|---|
| Names, e-mail addresses, phone numbers | Staff of grid operators and authorities | E-mail signatures and letters | No. The date and the organisation are needed, the person is not. |
| Names, roles | Client employees (project managers, site staff) | Weekly reports, e-mails | No for the status. Yes for the reviewer field in the decision log. |
| Reviewer name, decision, comment, timestamps | Project managers who review | Decision log (SQLite) | Yes, for accountability. See the safeguards in section 6. |
| Names, addresses, plot numbers, bank details (IBAN) | Landowners | Lease correspondence (pilot only, if in scope) | No. Lease documents should stay out of the pilot scope unless a deadline depends on them. |
| Organisation names, project names, dates, capacities | Not personal data | All documents | Yes. Kept on purpose. |

**Special categories (Art. 9) and criminal data (Art. 10):** not expected. A sick note mentioned in a weekly report ("site manager on sick leave") would be health data. Assumption: such text is rare. The pilot instructions for report writers must say that health details do not belong in project reports.

**Pseudonymised, not anonymised.** Presidio replaces names, e-mail addresses, phone numbers and IBANs with stable placeholders such as `<PERSON_1>`. The mapping stays on the client's server, so the data remains personal data under GDPR for the client. For OpenAI, the excerpts are much less identifying, but organisation names, dates and project context remain. They are treated as personal data in this document.

---

## 4. Data flow map

```mermaid
flowchart LR
    subgraph Client["Client environment (EU)"]
        A["Project mailboxes and SharePoint folders (pilot: read-only via Microsoft Graph)<br/>weekly reports, grid operator and authority e-mails, milestone plans"] --> B["load_project<br/>raw documents in memory only"]
        U["PM pastes or uploads a letter (Streamlit)<br/>.txt, .eml, text PDF; up to 20,000 characters / 2 MB"] --> P["Local parsing (mvp/letters.py, pypdf)<br/>original in server memory for that session only"]
        P -- "one extra document for one run" --> B
        N["Local client, e.g. n8n<br/>POST /assess with a project ID only"] --> API["mvp/api.py (FastAPI)<br/>127.0.0.1"]
        API -- "project ID" --> B
        B --> C["redact_pii (Presidio)<br/>names, e-mails, phones, IBANs to placeholders"]
        C --> D["retrieve + rerank<br/>local embeddings, up to 4 relevant documents"]
        F["check_and_score<br/>deterministic rules set the colour"]
        G["human_review (Streamlit)<br/>PM sees original quote, approves or rejects"]
        H[("Decision log (SQLite)<br/>status, source, pseudonymised quote, reviewer, comment")]
        I["CSV export"]
        F --> G --> H --> I
        F -- "draft with placeholders, PENDING_PM_APPROVAL" --> API
        H -- "GET /decisions: no reviewer, comment or review times" --> API
        H -- "approved statuses only, no reviewer data" --> MCP["mvp/mcp_server.py (MCP, stdio)<br/>read-only, started by the MCP client"]
    end
    D -- "pseudonymised excerpts (HTTPS)" --> E["OpenAI API<br/>OpenAI Ireland Ltd, processor"]
    E -- "date, quote, rationale" --> F
    C -. "traces of redacted LLM calls only" .-> L["LangSmith EU region<br/>GCP europe-west4"]
    I --> T["Tableau dashboard (pilot)<br/>CEO view"]
    MCP -- "F11: tool answers with placeholders" --> M["MCP client and its model provider<br/>e.g. Claude Desktop, Anthropic"]
```

| # | From | To | Data | Personal data after controls | Location |
|---|---|---|---|---|---|
| F1 | Mailboxes, shared drives | MVP | Original documents | Full | Client EU. Pilot target design: read-only Microsoft Graph connector, limited to the pilot projects' shared mailboxes (Exchange RBAC for Applications) and SharePoint sites (Sites.Selected); not built. Strategic plan, section 6. |
| F2 | `load_project` | `redact_pii` | Original documents | Full, in memory only. LangGraph does not save `raw_documents` to disk (`UntrackedValue` in `mvp/graph.py`). | Client server |
| F3 | `redact_pii` | `retrieve` | Pseudonymised documents | Placeholders | Client server |
| F4 | `retrieve` | OpenAI API | Up to 4 whole pseudonymised documents whose chunks ranked highest, by default grid operator correspondence only. If retrieval fails, all documents of the project are sent. | Placeholders, plus organisation and project context | OpenAI (see section 8) |
| F5 | OpenAI | `check_and_score` | Date or offset, quote, English translation, rationale | Placeholders | Client server |
| F6 | `human_review` | Decision log | Status, source ID, quote, rationale, model, reviewer, comment, timestamps | Reviewer name and comment. Quote and rationale keep their placeholders (see section 9). | Client server |
| F7 | Decision log | Tableau | Status per project and run, through `decisions_export.csv` | No reviewer data: the export leaves out the reviewer, comment and review times, and runs with an uploaded letter (`mvp/store.py`, checked by tests). Quotes and rationales keep their placeholders (see section 12). | Tableau Cloud (pilot) |
| F8 | LLM calls | LangSmith | Inputs and outputs of the LLM call, latency, cost. Evaluation runs (`mvp/evaluate.py`, synthetic data only): the top-level run with the draft and the pseudonymised documents the LLM saw, plus the judge calls (`gpt-5.4-mini`) on the same text; the graph's steps are not traced. | Placeholders only, if tracing is limited to the LLM call | LangSmith EU (GCP europe-west4, verified) |
| F9 | PM ("Check a new letter" page) | `load_project`, then F3–F6 | One pasted or uploaded letter (.txt, .eml or a PDF with a text layer, parsed locally; up to 20,000 characters and 2 MB), added to one project for one run as grid operator correspondence | The original letter is held in server memory for that browser session only (Streamlit session state and the file uploader) and is never written to disk. The workflow passes it in an `UntrackedValue` channel; the checkpoint holds only its redacted text. Run ID `<project>:UPLOAD-<timestamp>`, source ID `UPLOAD-<timestamp>`. The decision is recorded in the decision log (database), but is left out of the CSV export used by Tableau (`DecisionStore.export_csv`) and does not change the portfolio or the CEO report. | Client server |
| F10 | Local client such as n8n | `POST /assess` on `mvp/api.py`, then F2–F5 | Request: a project ID only. The API does not accept documents; it reads them from the server's own data. Response: the draft status, source ID, quote, translation and rationale, always marked `PENDING_PM_APPROVAL`. The API has no way to approve or reject. `GET /decisions` returns decisions without reviewer, comment or review times; `GET /health` returns only the backend, the circuit state and the data label. | Placeholders such as `<PERSON_1>` in quote and rationale; no reviewer data | Client server (127.0.0.1) |
| F11 | `mvp/mcp_server.py`, started by an MCP client such as Claude Desktop over stdio on the user's computer | The MCP client, and from there the client's model provider | `get_portfolio_status`: project ID, name, technology, capacity, deadline, planned commissioning date, reported status, and the latest approved evidence status with run ID, run and decision dates, expected date, buffer, source ID, model and report section, plus `superseded_by_newer_run` and `status_note` (which can name the run ID of a newer pending or rejected run). `get_project_evidence`: the same project fields and the approved statuses of one project with source ID, quote (original and English) and rationale. Only approved statuses; no rejected or open drafts, no uploaded-letter runs (`:UPLOAD-`). The server reads the decision log and, read-only, the run IDs in the checkpoint database. Every answer carries `data_label`, `ai_generated` and `model`. | No reviewer, comment or review-opening time; the decision time (`decided_at`) is included, without the reviewer. Quotes and rationales keep their placeholders such as `<PERSON_1>`. Organisation names, project names, dates and project context remain. | User's computer (server, stdio, no network port), then the model provider of the MCP client (outside the client environment) |

**Design rule:** raw text never leaves the client environment. Only F4, F8 and F11 cross to a recipient outside it, and all three carry pseudonymised text. F4 and F8 go to processors. F11 goes to the model provider of whichever MCP client the user runs, so it is allowed only with synthetic data until the checks in sections 8 and 12 are done.

---

## 5. Record of processing activities (Art. 30)

| ID | Processing activity | Purpose | Data subjects and data | Legal basis | Recipients | Retention |
|---|---|---|---|---|---|---|
| P1 | Draft project status from documents. Ad-hoc checks of a single new letter on the "Check a new letter" page have the same purpose and legal basis. | Give the PMO an evidence-linked RAG status and early warning on EEG deadlines | Third-party contacts and employees named in documents (names, contact details), pseudonymised before the LLM call | Art. 6(1)(f): interest in timely, accurate project reporting and meeting regulatory deadlines | OpenAI (processor) | Not stored by the MVP beyond the run. OpenAI: up to 30 days for abuse monitoring by default ([OpenAI, your data](https://developers.openai.com/api/docs/guides/your-data), verified), or zero if Zero Data Retention is approved |
| P2 | Human review and decision log | Accountability: who approved which status, on which evidence, and why a flag was rejected | Project managers: name, decision, comment, review timestamps | Art. 6(1)(b) (the review is part of the PM's job) and Art. 6(1)(f) (audit trail) | Internal only: PMO, CEO report | 3 years after project commissioning (assumption, to align with the client's project file policy) |
| P3 | Monitoring and evaluation (LangSmith) | Check quality, latency and cost of AI calls; run evaluations | Pseudonymised excerpts in traces. The evaluation judge (`gpt-5.4-mini`) runs only on synthetic data. The Round 2 evaluation datasets (`mvp/evaluate.py`) hold only the project ID, project name, reported status and reference answers; the Round 1 datasets (`langsmith/run_evaluation.py`) hold the full synthetic v1 documents, with invented names. | Art. 6(1)(f): interest in a reliable, controlled AI system | LangChain (processor) | 14 days (base tier) for routine traces ([LangSmith usage and billing](https://docs.langchain.com/langsmith/usage-and-billing), verified). Evaluation datasets: synthetic only, so no limit is needed |
| P4 | CEO report and dashboard | Portfolio overview for management | Project data only; no reviewer names | Not personal data if the export is aggregated | Tableau (processor, pilot) | Same as the status history |
| P5 | Contact directory for redaction | Catch names the NER model misses (deny-list) | Names of known contacts at grid operators and authorities | Art. 6(1)(f): interest in removing personal data before the LLM call. This is processing in order to protect data subjects | None, local only | Updated when the source contacts list changes; no copies |
| P6 | Read access to approved statuses through an MCP client | Answer portfolio questions with cited sources | As F11: project data and approved statuses with pseudonymised quotes and rationales; no reviewer data | Art. 6(1)(f), same interest as P1 and P4 (assumption, to be confirmed by the DPO) | Model provider of the MCP client (processor, open) | Set by the provider, see section 9 |

**Why not § 26(1) BDSG for employee data.** In C-34/21 (30 March 2023), the CJEU held that a nearly identical general clause in Hessian law is not a "more specific rule" under Art. 88(1) GDPR. Commentators conclude that § 26(1) sentence 1 BDSG can no longer be relied on, and that Art. 6(1)(b) and (f) GDPR replace it almost one-for-one ([CMS](https://cms.law/de/deu/legal-updates/eugh-keine-generalklauseln-im-beschaeftigtendatenschutz), verified). This document therefore uses Art. 6 directly.

**Why not consent.** Consent from grid operator staff is impractical, and consent from employees is rarely free in an employment relationship. Legitimate interest with a documented balancing test fits better.

**Balancing test for P1 (short form).**

- *Interest:* the client must know early whether a grid connection date threatens an EEG deadline. Missed deadlines can cost penalties under § 55 EEG.
- *Necessity:* the status needs the date and the sender organisation, not the person. Pseudonymisation removes the person before the LLM call, so the processing is limited to what is necessary.
- *Impact on data subjects:* low. The contacts wrote business e-mails in a professional role and can expect them to be read and filed. Nothing is decided about them.
- *Result:* the client's interest prevails, provided the controls in section 6 are in place.

---

## 6. Short DPIA

### 6.1 Is a DPIA required?

| Test | Result |
|---|---|
| Art. 35(3) GDPR mandatory cases | No systematic evaluation of persons with legal effects, no large-scale special categories, no public monitoring. |
| German DSK list under Art. 35(4), entry 8: large-scale processing of data on employee behaviour ([DSK list v1.1, 17 Oct 2018](https://www.lda.brandenburg.de/sixcms/media.php/9/DSFA_Muss_Liste_Allgemein_17102018.pdf), verified) | Not met by design: the system assesses projects, not people. But the decision log stores reviewer names and review timestamps, which could be misused to measure individual review behaviour. |
| DSK list entry 11: AI used to process personal data to steer interaction with data subjects or to evaluate personal aspects (verified, same source) | Not met: the AI extracts dates from business correspondence. It does not interact with, or evaluate, the people named in it. |
| Other risk factors | New technology (LLM), transfer to a US-owned processor, employee data. |

**Conclusion:** a DPIA is probably not mandatory (assumption). It is carried out anyway as a short DPIA, because two risk factors are present and a works council or DPO will ask for it. It covers P1 and P2 together, the highest-risk combination.

### 6.2 Description

The system reads project documents, removes personal identifiers, sends the relevant excerpts to an LLM, applies deterministic rules to set a colour, and asks a project manager to approve or reject the result. See sections 4 and 5.

### 6.3 Necessity and proportionality

- The purpose (early warning on deadlines) cannot be met without reading correspondence, because the dates are in the e-mails.
- The person is not needed, so names are pseudonymised before the LLM call.
- Retrieval sends at most four documents of the project, by default only grid operator correspondence, not the whole mailbox. If retrieval fails, all documents of that one project are sent.
- The reviewer is stored only because accountability requires it. No view groups or counts decisions by reviewer (rule in `mvp/store.py`).

### 6.4 Risks and measures

Scales: likelihood and severity 1 (low) to 4 (high), before and after measures. Scores are estimates.

| # | Risk to data subjects | L × S before | Measures | L × S after |
|---|---|---|---|---|
| D1 | Names and contact details reach the LLM provider and are kept or misused | 3 × 2 | Presidio pseudonymisation with a German and an English model and a contact deny-list (synthetic test with the current code, `mvp/results/pii_check_synthetic.json`: names left in 0 of 216 documents with the deny-list, and in 13 with the first NER pass alone); DPA with OpenAI; API data not used for training by default (verified); Zero Data Retention requested for the pilot | 1 × 2 |
| D2 | Redaction misses a name, for example an unusual spelling or a name in a scanned PDF | 3 × 2 | Deny-list from the contact directory; pilot checks a sample of redacted excerpts each week; scanned PDFs out of pilot scope | 2 × 2 |
| D3 | The decision log is used to rate individual project managers (speed, rejection rate) | 2 × 3 | Product rule: projects, not people; no reviewer analytics in code; works agreement that forbids performance evaluation from the log; ROI time measurement only in aggregate | 1 × 3 |
| D4 | Raw documents end up in LangSmith traces | 3 × 2 | In the app and the API, tracing stays off, because the output of `load_project` holds the original documents (rule in the `mvp/graph.py` docstring; the code does not enforce it, so `LANGSMITH_TRACING` must stay unset). Evaluation runs on synthetic data are traced, but only the top-level run with pseudonymised text, not the graph's steps (`mvp/evaluate.py`). For real data, tracing stays limited to redacted LLM calls (pilot measure): trace only the LLM call or hide inputs of earlier nodes; base retention 14 days; LangSmith EU region | 1 × 2 |
| D5 | Data is transferred to the US without adequate protection | 2 × 3 | OpenAI Ireland Ltd as contracting party; SCCs in both DPAs; EU data residency where available for the chosen model; transfer impact assessment before the pilot | 1 × 3 |
| D6 | A wrong status leads to a wrong action against a contractor or authority | 2 × 2 | Every status cites its source; human approval; NO_EVIDENCE when the quote cannot be checked. This mainly affects the company, not individuals | 1 × 2 |
| D7 | Data subjects cannot exercise their rights because nobody knows where their data is | 2 × 2 | Section 7: rights procedure, deletion by source ID, short retention | 1 × 2 |

### 6.5 Residual risk and outcome

Residual risk is low (assumption) if all measures in 6.4 are in place before real data is used. No prior consultation with the supervisory authority (Art. 36) is expected. The DPIA must be reviewed after the pilot, and whenever the model, the provider or the document types change.

---

## 7. Data subject rights

| Right | How the system supports it | Gap |
|---|---|---|
| Information (Art. 13 and 14) | Employees: notice in the internal privacy policy and the works agreement. Third-party contacts: their data comes from their own e-mails (Art. 14). The client's general business-partner privacy notice is extended to name AI-assisted processing and the processors. | Text to be written for the pilot. |
| Access (Art. 15) | The DPO answers an access request with a one-off query on the decision log, by reviewer or by source ID. This is a documented exception to the "no reviewer analytics" rule in `mvp/store.py`: it is used only for data subject requests, and each query is logged. Documents themselves stay in the client's mail and file systems, which already handle access requests. | No reviewer view is added to the app. The query log is a pilot task. |
| Rectification (Art. 16) | Decisions are never changed (audit rule). A correction is a new run with a new decision and a comment. | None. |
| Erasure (Art. 17) | Decision log (pilot): the log stores a reviewer ID from the company's single sign-on instead of a name. The mapping from ID to name stays in the identity or HR system. Erasure removes the mapping, so the log stays append-only and the decision is kept (the audit purpose continues). LangSmith: delete traces through the API ([LangSmith data purging](https://docs.langchain.com/langsmith/data-purging-compliance), verified; deletion runs in a weekly job and must be checked). OpenAI: no copy beyond the abuse-monitoring period, zero with ZDR. | In the MVP the reviewer field is free text, so the reviewer ID is a pilot change, not current behaviour. |
| Restriction (Art. 18) | Exclude a source ID from retrieval. | Not built. |
| Objection (Art. 21) | Possible because P1 rests on Art. 6(1)(f). If a contact objects, their name is added to the deny-list, so it is always redacted before the LLM call. The business document itself is still needed. | None. |
| Portability (Art. 20) | Not applicable: processing is not based on consent or contract with the data subject (Art. 20(1)). | n/a |
| Automated decisions (Art. 22) | Not applicable. A person decides, and the decision is about a project. | n/a |

Reviewer comments are free text and are stored in the decision log, so reviewers are told not to write the names of third parties in comments.

`GET /decisions` in the local API (`mvp/api.py`) leaves out the reviewer, the comment and the review times, which supports the rule that the system assesses projects, not people.

---

## 8. Third-party and cross-border transfers

| Processor | Where data is processed | Transfer mechanism | Status |
|---|---|---|---|
| OpenAI (API) | By default, possibly outside the EEA. EU data residency is a project setting (`eu.api.openai.com`) for eligible organisations; it requires contacting OpenAI sales, and inference runs in the EU only where the region supports regional processing for that endpoint ([OpenAI data residency](https://developers.openai.com/api/docs/guides/data-residency), verified). | DPA section 4.1: SCCs (2021) or an adequacy decision (verified). The DPA does not mention the EU-US Data Privacy Framework. | Open: whether OpenAI offers EU data residency to this account for `gpt-6-luna` (primary) and `gpt-5.4-mini` (fallback), and at what cost. The MVP currently runs on a standard project without residency. |
| LangChain (LangSmith) | EU region: GCP europe-west4 (Netherlands); authentication data on AWS eu-central-1. Billing data only in the US. No EU contracting entity ([regions FAQ](https://docs.langchain.com/langsmith/regions-faq), verified). | SCCs Module 2, Irish law ([standard DPA](https://www.langchain.com/standard-dpa), verified). | Open: section 2.3 of the DPA lets LangChain act as an independent controller for product improvement unless the customer opts out. Opt out before the pilot. |
| Tableau Cloud | Salesforce data centre chosen at purchase | Salesforce DPA (open) | Pilot only. Choose an EU site. |
| MCP client model provider (Anthropic, if Claude Desktop is used) | Outside the client environment; for Anthropic, not checked where inference runs for this account (open). | Anthropic DPA, effective 24 Feb 2025: EU SCCs Module 2 and/or 3, Irish law for the SCCs; the DPA does not mention the EU-US DPF ([Anthropic DPA](https://www.anthropic.com/legal/data-processing-addendum), verified 2026-12-05). Commercial Terms: DPA incorporated by reference, EEA customers contract with Anthropic Ireland, Limited, no training on customer content ([Commercial Terms](https://www.anthropic.com/legal/commercial-terms), verified 2026-12-05). | Open. Consumer plans (Free, Pro, Max) are under the Consumer Terms: since the update of 28 Aug 2025, chats may be used for training if the user allows it, with five years' retention in that case, otherwise 30 days ([Anthropic, consumer terms update](https://www.anthropic.com/news/updates-to-our-consumer-terms), verified 2026-12-05). So client data must never go through a consumer account. |

MCP clients are chosen by the user, not by the server. The MCP server cannot see or control which model provider the client sends its answers to. Any MCP client used with real data needs its own DPA check, transfer assessment and admin settings; this document checks only Anthropic as the documented example.

**EU-US Data Privacy Framework.** The General Court dismissed the Latombe challenge to the DPF adequacy decision on 3 September 2025, and the claimant appealed to the CJEU on 31 October 2025 ([WilmerHale](https://www.wilmerhale.com/en/insights/blogs/wilmerhale-privacy-and-cybersecurity-law-blog/20251201-european-court-of-justice-to-review-challenge-to-eu-us-data-privacy-framework), verified). Neither DPA relies on the DPF, so this project does not depend on its outcome. The SCC route still needs a short transfer impact assessment (open).

**Why pseudonymisation matters for transfers.** Pseudonymisation before the API call lowers the risk of a transfer, because the recipient cannot link the excerpts to a named person without the mapping, which stays with the client. It does not remove the need for a transfer mechanism.

**Round 1 POC.** The n8n POC read synthetic documents from the public repository and called OpenAI without redaction. This was acceptable only because the data was synthetic. The POC must not be used with real data.

---

## 9. Retention schedule

| Data | Where | Retention | Basis |
|---|---|---|---|
| Original documents | Client mail and file systems (not the MVP) | Business letters: 6 years; invoices and booking vouchers: 8 years; books and annual accounts: 10 years ([IHK Ostbrandenburg](https://www.ihk.de/ostbrandenburg/zielgruppeneinstieg-gruender/steuern-und-finanzen/aufbewahrungsfristen-fuer-geschaeftsunterlagen-1957934), § 257 HGB, § 147 AO, verified) | Already governed by the client's records policy. The MVP does not create a second copy. |
| Raw documents in the MVP | Memory during a run | Until the run ends | Never saved to disk. |
| Pseudonym mapping | Memory only: during the run, and in the review app's cache (up to 40 projects) while the app runs | Until the run ends or the app stops | Never saved. The app rebuilds the same mapping from the documents to show the original quote and rationale to the reviewer. |
| Workflow checkpoints | `mvp/runtime/checkpoints.sqlite` | Until the decision is recorded, then delete (assumption). No code deletes checkpoints yet, so today they are kept until removed by hand. | Checked on 2026-12-02: with redaction on (the default), checkpoints hold the pseudonymised text of all documents of each project (not only those sent to the LLM), the draft status, and the reviewer name and comment. A run on all 30 synthetic projects found no original name, e-mail address or phone number in the file. The original documents are not saved (`UntrackedValue`). If redaction is turned off (`PMO_REDACT_PII=false`), checkpoints hold the original text, so it must stay on for any data with names. |
| Decision log | `mvp/runtime/pmo.sqlite` and its CSV export | 3 years after commissioning of the project (assumption) | Audit trail for status decisions. The log stores the pseudonymised quote and rationale with their placeholders, not the original text; the review page restores names on screen only. The reviewer name and the free-text comment are stored as entered, so a comment can contain a name. The EU AI Act's six-month log rule (Art. 26(6)) applies to high-risk systems only and is not required here. |
| Uploaded letters ("Check a new letter") | Original: server memory of the Streamlit session. Redacted text: `checkpoints.sqlite`. Decision: decision log (not the CSV export for Tableau) | Original: until the browser session ends or the app stops. Redacted text and decision: as for workflow checkpoints and the decision log above | Never written to the data files. Deleting checkpoints after the decision is still open (section 12). |
| LangSmith traces | LangSmith EU | 14 days (base); no extended retention for real data | Debugging and cost monitoring need only recent traces. |
| OpenAI API logs | OpenAI | Up to 30 days by default; zero with ZDR | Abuse monitoring by OpenAI. |
| MCP tool answers | MCP client's chat history and its model provider | Set by the provider and plan. Anthropic consumer plans: 30 days, or five years if training is allowed. Business plans: per the Commercial Terms and admin settings (not checked) | Not controlled by the MVP. |
| Evaluation datasets | LangSmith, repository | Unlimited | Synthetic only. Real data must never be copied into a dataset, because datasets are not deleted by trace retention (verified). |

---

## 10. Employees and the works council

Where the client has a works council, the pilot needs a works agreement (Betriebsvereinbarung) first. Co-determination under § 87(1) no. 6 BetrVG applies to technical systems that are *capable* of monitoring employee behaviour or performance, whether or not the employer intends to.

The ArbG Hamburg (16 January 2024, 24 BVGa 1/24) found no co-determination right when employees used ChatGPT through private accounts the employer could not access. The commentary notes that the assessment changes when the employer provides the tool and can access usage data ([CMS](https://cms.law/de/deu/legal-updates/kein-mitbestimmungsrecht-des-betriebsrats-bei-chatgpt-amp-co), verified). Evidence-Based PMO is the second case: the employer runs it and the decision log stores who approved what and when. So co-determination should be assumed.

Proposed content of the works agreement:

- Purpose limited to project status reporting.
- No evaluation of individual employees from the decision log or from review times.
- Time savings for the ROI are measured in aggregate, per project, not per person.
- Access to the decision log limited to the PMO and audit.
- Retention as in section 9.
- Training under Art. 4 EU AI Act (AI literacy) for all reviewers.

---

## 11. Measures in place and planned

| Measure | Status on 2026-12-02 |
|---|---|
| Only synthetic data accepted by the MVP | In place (`mvp/graph.py`) |
| Raw documents never saved by LangGraph | In place (`UntrackedValue`) |
| Only selected document fields sent to the LLM (`author` is not sent) | In place (`mvp/llm.py`) |
| No reviewer analytics | In place as a code rule (`mvp/store.py`) |
| Secrets in `.env`, never committed | In place |
| Presidio pseudonymisation (German and English models, contact deny-list) | In place (`mvp/pii.py`), tested on synthetic data only |
| Retrieval of relevant documents only (up to 4 per project) | In place (`mvp/retrieval.py`) |
| LangSmith tracing | App and API: off, not enforced in code (`LANGSMITH_TRACING` must stay unset). Evaluation on synthetic data: traced, top-level runs with pseudonymised text only (`mvp/evaluate.py`). For real data, limiting traces to redacted LLM calls is a pilot measure |
| Deletion of workflow checkpoints after the decision | Pilot |
| pypdf parses PDFs locally; no document is sent to an external parsing service | In place (`mvp/letters.py`) |
| CSV export for Tableau without reviewer, comment and review times, and without uploaded-letter runs | In place (`mvp/store.py`) |
| Uploaded letters: original kept in server memory for the session only, never in the data files; runs kept out of the portfolio and CEO report | In place (`mvp/letters.py`, `mvp/graph.py`, `mvp/views.py`) |
| "This letter is synthetic" checkbox on the upload page | In place, but a self-declaration by the user, not a technical control |
| Local API: no endpoint to approve or reject; `GET /decisions` without reviewer data | In place (`mvp/api.py`) |
| MCP server read-only: no tool can change, approve or reject a status; no LLM calls; checkpoint database opened read-only | In place (`mvp/mcp_server.py`, tests in `mvp/tests/test_mcp_server.py`) |
| MCP answers without reviewer, comment, review-opening time and uploaded-letter runs (the decision time is included) | In place (`mvp/mcp_server.py`) |
| MCP server only with synthetic data; decide per MCP client whether it may be used in the pilot (business plan with DPA, no consumer accounts, transfer assessment) | Before the pilot |
| API key (`PMO_API_KEY`) required for the local API | Before the pilot. The MVP default is no key (section 12) |
| DPAs with OpenAI and LangChain, LangSmith product-improvement opt-out | Before the pilot |
| EU data residency or Zero Data Retention with OpenAI | Before the pilot, depends on OpenAI approval |
| Transfer impact assessment | Before the pilot |
| Privacy notices for employees and business partners | Before the pilot |
| Works agreement | Before the pilot, where a works council exists |
| Reviewer ID from Entra ID single sign-on instead of a typed name in the decision log; erasure removes the ID-to-name mapping | Pilot (target design, not built) |
| DPO review of this document and the DPIA | Before the pilot |
| Data minimisation at ingestion: the connector reads only the mailbox folder that the forwarding rule fills (grid operator and authority senders), not the whole project mailbox, which also holds internal e-mails the status does not need. The DPO confirms the folder rule before M-3. | Pilot (target design, not built) |
| Least-privilege access: no tenant-wide mail or SharePoint permission; Exchange RBAC for Applications and Sites.Selected only; scope reviewed when a project joins or leaves the pilot. | Pilot (target design, not built) |

---

## 12. Limitations and open checks

- The assessment is based on the MVP as built on 2026-12-02 and on synthetic data. A real deployment may involve other document types (scanned PDFs, lease contracts) that need a new review.
- Presidio results come from 216 synthetic documents. Real names, spellings and layouts will differ. Redaction quality must be measured in the pilot.
- The decision log stores the pseudonymised quote and rationale (checked in the code on 2026-12-02). Placeholders cannot be read back from the log alone, but the same mapping can be rebuilt from the source documents, so the log is still treated as personal data. The reviewer name and free-text comment are personal data in any case.
- Workflow checkpoints hold pseudonymised copies of all project documents plus reviewer names and comments, and no code deletes them yet. Deleting them after the decision must be built before the pilot. With `PMO_REDACT_PII=false` they would hold original text.
- In the app and the API, LangSmith tracing is off by configuration only. A reviewer of the pilot setup must check that `LANGSMITH_TRACING` is not set. The evaluation script turns tracing on for its own process and is used with synthetic data only.
- **Uploaded letters.** The "This letter is synthetic" checkbox is a self-declaration, not a technical control: the app cannot tell a real letter from a synthetic one. Real letters must not be uploaded before the pilot measures in section 11 are in place.
- **.eml files.** Only the subject, the body (the plain text part, or the HTML part converted to text) and the Date header are used; the date only fills the letter date field. From, To and Cc display names, Received lines, Message-ID and attachments are not passed on. The subject and body can still contain names and go through redaction like all text. Presidio's entity list does not include IP addresses, so an IP address written in the body would not be redacted.
- **CSV export of the decision log.** `decisions_export.csv` leaves out decisions on uploaded letters and the reviewer, comment and review time columns (checked by tests); all of them stay in the database. The download on the Decision log page still contains every column, so it must not be shared without removing them. The exported quotes and rationales keep their placeholders, but must be checked for personal data before anything is published on Tableau Public.
- **Local API.** `mvp/api.py` is started with uvicorn, which binds to 127.0.0.1 by default and in the documented command. The code does not prevent a non-local bind, and it starts without a key. With `PMO_API_KEY` empty, which is the MVP default, any local process can call the API. A key is required for the pilot (section 11).
- **n8n and the API.** `POST /assess` accepts only a project ID, so a caller such as n8n never holds the original documents through this API; it receives only the draft with placeholders. If a later version accepted documents, n8n would hold unredacted text: it must then run self-hosted inside the client environment, with saving of execution data turned off (decision of 2026-12-01). n8n Cloud would be a further processor and a further transfer, and is out of scope.
- **MCP server.** Tool answers leave the client environment through the MCP client, and the server has no control over that recipient. `data_label: "synthetic"` in the answers is a constant in the code (`DATA_LABEL` in `mvp/mcp_server.py`), not a check of the data; the server also reads the project fields from the data file without checking their label. The real guard is that the workflow refuses any project whose `data_label` is not `synthetic` (`redact_pii` in `mvp/graph.py`), so the decision log holds only runs on synthetic projects today. Uploaded letters are the exception (self-declared as synthetic), and their runs are left out of the answers. If the guard is lifted for the pilot, the label must come from the data. Like F7, the pseudonymised quotes still contain organisation names, dates and context, and a placeholder can be linked back with the source documents, so they are treated as personal data. The server was not tested in Claude Desktop itself (see `docs/STATUS.md`).
- OpenAI's [data residency guide](https://developers.openai.com/api/docs/guides/data-residency) (checked 2026-12-09) lists GPT-6 Luna (`gpt-6-luna`, primary) as supported for EU data residency. Still open: whether this account is eligible (through OpenAI sales), at what cost, and the status of the fallback `gpt-5.4-mini`. The MVP currently runs on a standard project without residency.
- Pilot ingestion through Microsoft Graph and Entra ID sign-in are a target design (strategic plan, section 6). The record of processing (P1, P2) must be checked again once the connector is built.
- Legal bases and the DPIA threshold are working assessments. They must be confirmed by a DPO or lawyer.
