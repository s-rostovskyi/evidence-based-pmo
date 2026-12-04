# EU AI Act compliance documentation

**Product:** Evidence-Based PMO, an AI portfolio status assistant
**Client (fictional):** a Berlin-based developer and EPC contractor for solar parks and battery storage, 50–250 employees
**Document status:** working assessment for the Round 2 MVP, prepared 2026-11-30 and updated 2026-12-03. The MVP was built and tested on synthetic data on 2026-12-02 ([MVP documentation](../mvp/mvp_documentation.md)); the classification is unchanged. Measures are marked as in place only where they exist in the MVP and were tested; all others are still planned. This is not legal advice. A qualified lawyer must review it before a pilot with real data.
**Legal text used:** Regulation (EU) 2024/1689 (AI Act) as amended by Regulation (EU) 2026/1744 (Digital Omnibus on AI), read in the consolidated version as at 27 July 2026 on the [AI Act Service Desk](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-113). Checked on 2026-11-30.

## Summary

| Question | Answer |
|---|---|
| Is it an AI system under Art. 3(1)? | Yes. It uses an LLM to infer content and recommendations from documents. |
| Is it a prohibited practice (Art. 5)? | No. |
| Is it high-risk under Art. 6(1) / Annex I? | No. It is not a safety component of a regulated product. |
| Is it high-risk under Art. 6(2) / Annex III? | No, for the documented intended purpose. Two borderline areas were checked: critical infrastructure (point 2) and workers' management (point 4). |
| Transparency (Art. 50)? | Art. 50(1) most likely does not apply. Art. 50(2) may apply to the AI-drafted rationale text. We treat it as applicable. The MVP marks AI output in a machine-readable way (in place, tested on synthetic data). |
| AI literacy (Art. 4)? | Yes. It applies to every provider and deployer, whatever the risk class. |
| **Working classification** | **Minimal risk (not high-risk), with Art. 4 AI literacy and precautionary Art. 50(2) transparency measures.** |
| Conformity assessment required? | No. Art. 43 applies only to high-risk systems. Section 6 gives a voluntary self-assessment against the high-risk requirements, so that the client can see the gap if the intended purpose ever changes. |
| External cross-check | FLI Compliance Checker (2024 text) returned Art. 50(2) and Art. 4 only; see section 9. |

The classification depends on the intended purpose. If the client uses the system to evaluate or rank project managers, it may become high-risk under Annex III point 4(b) (see step 5b in section 3, and section 5).

## 1. System description and intended purpose

**Status on 2026-12-03.** The Round 2 MVP was built and tested on synthetic data on 2026-12-02. The classification in section 3 is unchanged.

**What the MVP does.** Evidence-Based PMO reads weekly project reports, grid-operator and permit correspondence, and milestone plans for each project. An LLM extracts dated facts with an exact quote and the source document. Deterministic code checks that the quote exists in the source, calculates the time buffer to the EEG realisation deadline and sets the RAG (red/amber/green) colour. If the evidence check fails, the result is `NO_EVIDENCE`, never a colour. The LLM also drafts a short rationale with citations. A project manager approves or rejects each status. Rejections need a comment and are logged. Only approved statuses reach the CEO report. In the MVP, all documents are synthetic.

**Intended purpose (Art. 3(12)).** To support the PMO in preparing an evidence-based portfolio status of solar and battery storage projects under development, and to give early warning of projects at risk of missing EEG realisation deadlines. The output is a draft for human approval.

**Explicitly not intended (documented exclusions):**

- Evaluating, scoring, ranking or monitoring project managers or other workers
- Decisions on promotion, termination, task allocation or pay
- Controlling, operating or protecting energy equipment, grid connections or grid operations
- Contacting grid operators or authorities, or publishing a status, without human approval
- Giving legal advice or deciding which legal deadline applies

**MVP architecture (Round 2, built).** LangGraph workflow with a human-in-the-loop interrupt, retrieval over correspondence (RAG) with a reranker, Presidio masking of personal data before LLM calls, OpenAI models through the API (`gpt-6-luna`, fallback `gpt-5.4-mini`), LangSmith traces for evaluation runs on synthetic data, a Streamlit interface, a local API and a SQLite decision log. All data in the repository is synthetic or public.

## 2. Roles in the AI value chain

| Actor | Role under the AI Act | Why |
|---|---|---|
| Client (the developer), if it builds the system itself or has it built and uses it under its own name | **Provider and deployer** | Art. 3(3) covers whoever develops a system or has it developed and "puts the AI system into service under its own name or trademark, whether for payment or free of charge". Art. 3(11) includes supply "for own use". |
| Client, if it buys the product from a vendor | **Deployer** (Art. 3(4)) | It uses the system under its authority in a professional context. |
| Evidence-Based PMO as a commercial product (see the [strategic plan](strategic_plan.md)) | **Provider** | It would place the system on the market under its own name. |
| OpenAI (or the replacement model provider) | **Provider of a general-purpose AI model** | Its duties sit in Chapter V (Art. 53 and following). It is not the provider of this AI system. |
| Project managers, PMO, CEO | Users within the deployer | Not separate roles under the Act. AI literacy measures (Art. 4) cover them. |

Art. 25(1)(c) matters here. A deployer that changes the intended purpose of a non-high-risk system so that it becomes high-risk is treated as the provider of a high-risk system. If the client later used the tool to evaluate project managers, the client would take on the full provider obligations.

## 3. Risk classification, step by step

### Step 1. AI system definition: met

Art. 3(1) defines an AI system as "a machine-based system that is designed to operate with varying levels of autonomy" that infers outputs "such as predictions, content, recommendations, or decisions". The LLM infers dates, quotes and a rationale from unstructured text. The RAG rules alone would not be an AI system, but the system as a whole is.

### Step 2. Does it fall outside the Act's scope (Art. 2)? No.

It is used professionally in the EU, not for military, research-only or personal purposes.

### Step 3. Is it a prohibited practice (Art. 5)? No.

| Prohibited practice | Relevant? |
|---|---|
| Manipulative or deceptive techniques, exploiting vulnerabilities | No. Outputs are drafts with cited sources for professional reviewers. |
| Social scoring | No. It assesses projects, not people. |
| Emotion recognition in the workplace (Art. 5(1)(f)) | No. It does not process emotions, voice or biometrics. |
| Biometric categorisation, remote biometric identification, facial image scraping | No. It processes no biometric data. |
| Predicting criminal offences | No. |
| New prohibitions on non-consensual intimate imagery and child sexual abuse material (Art. 5(1)(ba), (bb), from 2 December 2026) | No. The system does not generate images. |

### Step 4. Is it high-risk under Art. 6(1) and Annex I? No.

Art. 6(1) covers safety components of products under the EU harmonisation legislation in Annex I (for example machinery or lifts). The system is office software for project reporting. It is not part of any such product.

### Step 5. Is it high-risk under Art. 6(2) and Annex III? No, for the documented intended purpose.

Two Annex III points need a careful look because of the sector and because the system processes information about work.

#### 5a. Annex III point 2: critical infrastructure

Point 2 covers "AI systems intended to be used as safety components in the management and operation of critical digital infrastructure, road traffic, or in the supply of water, gas, heating or electricity."

The client is in the electricity sector, so this point needs particular attention. Our answer is no, for three reasons:

1. **The system does not manage or operate infrastructure.** It reports on projects that are still under development or construction. It has no connection to grid control, SCADA or plant operation.
2. **It is not a safety component.** The Commission's [critical infrastructure guidance](https://ai-act-service-desk.ec.europa.eu/en/critical-infrastructure) asks whether a failure "could put people's lives and health at risk" and whether the system has a "direct safety function". It lists trouble-ticket management, grid forecasting and assistant or recommendation tools as examples that "lack a direct safety function". A wrong RAG status can cost money or time, but it cannot endanger health or safety.
3. **The Omnibus made this explicit.** The new Art. 6(1a) says systems "solely used for non-safety related aspects of user assistance, performance optimisation" and similar purposes "shall not qualify as safety components" ([Art. 6, consolidated](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-6)).

**Result:** not high-risk under point 2.

#### 5b. Annex III point 4: employment and workers' management

Point 4(b) covers systems "intended to be used to make decisions affecting terms of work-related relationships", "to allocate tasks based on individual behaviour or personal traits or characteristics" and "to monitor and evaluate the performance and behaviour of persons in such relationships" ([Annex III](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3)).

This is the real borderline case. Each project has a responsible project manager, so a red flag on a project can be read as a judgement on that person. Recital 57 explains why such systems are high-risk: they "may have an appreciable impact on future career prospects" and monitoring "may also undermine their fundamental rights to data protection and privacy" ([Recital 57](https://ai-act-service-desk.ec.europa.eu/en/ai-act/recital-57)).

Our answer is no, for the intended purpose:

1. **The object of assessment is the project.** The decisive inputs are external events, such as a grid-operator date or a permit letter, not the behaviour or performance of a person.
2. **The design excludes person-level outputs.** It has no scores, rankings or aggregations per project manager. The MVP's views group by project, not by person: the decision log has no filter or count by reviewer, and its export for Tableau leaves out the reviewer (tested). Grouping by phase and cause is still planned.
3. **A person decides.** The project manager will approve or reject every status. The system will not make or prepare decisions about work-related relationships.

**Reasonably foreseeable misuse (Art. 3(13))** is that management uses red flags or rejection rates to judge individual project managers. This is why the exclusion is a design rule and not only a statement. The measures are listed in section 5.

**Fallback argument, if an authority took a different view.** Even if the system were seen as falling under point 4, Art. 6(3) could apply. It allows an Annex III system not to be high-risk where it "does not pose a significant risk of harm" and, for example, performs "a narrow procedural task" or "a preparatory task to an assessment". The profiling override in Art. 6(3) ("shall always be considered to be high-risk where the AI system performs profiling of natural persons") must then be checked. We do not rely on this route, because it would add the documentation duty of Art. 6(4) and registration under Art. 49(2). We state it so that the client knows the next step if the purpose changes.

#### 5c. Other Annex III points

Points 1 (biometrics), 3 (education), 5 (essential services, credit, insurance), 6 (law enforcement), 7 (migration) and 8 (justice and democratic processes) do not match the intended purpose.

**Result of step 5:** not high-risk.

### Step 6. Do transparency obligations apply (Art. 50)?

Art. 50 has applied since 2 August 2026 ([Art. 113](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-113)). The Omnibus gave a four-month grace period for Art. 50(2) to generative systems placed on the market before that date. That grace period does not help this system, because it has not yet been put into service.

| Provision | Applies? | Reasoning and measure |
|---|---|---|
| 50(1): people must be informed that they are interacting with an AI system | Most likely not, as the exception for cases that are "obvious from the point of view of a natural person" who is reasonably well-informed should apply. | The users are trained project managers working in a tool built for AI drafting. As a simple precaution, every draft is still labelled "AI-drafted, needs approval" (in place in the MVP, tested). |
| 50(2): outputs generating synthetic text must be "marked in a machine-readable format and detectable as artificially generated" | **Possibly.** The rationale is AI-generated text. The exception for systems that "perform an assistive function for standard editing" or "do not substantially alter the input data" may cover extracted quotes, but probably not the free-text rationale. | We treat it as applicable. Each record in the decision log and CSV export carries `ai_generated = true`, the model name and the run ID (in place in the MVP, tested). Quotes are copied verbatim from the source and linked to it; the decision log stores them with personal data replaced by placeholders. |
| 50(3): emotion recognition or biometric categorisation | No | |
| 50(4): deep fakes, or AI text published to inform the public on matters of public interest | No | The status is an internal management report. |

### Step 7. AI literacy (Art. 4): applies

As amended by the Omnibus, Art. 4(1) says providers and deployers "shall take measures to support the development of AI literacy of their staff and other persons" who deal with the system. It adds: "This obligation does not require providers or deployers to guarantee any specific level of AI literacy of any individual" ([Art. 4](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-4)). It is a duty of effort, and it applies regardless of risk class. Planned measures are in section 5.

### Result

**Minimal risk.** The system is not prohibited and not high-risk. Art. 4 applies, and the Art. 50(2) measures, now in place in the MVP, are a precaution. The classification holds only while the intended purpose and the exclusions in section 1 hold.

## 4. Application timeline

| Date | What applies | Relevance |
|---|---|---|
| 1 Aug 2024 | AI Act enters into force | |
| 2 Feb 2025 | Chapters I and II: definitions, **AI literacy (Art. 4)**, prohibited practices (Art. 5) | Applies now |
| 2 Aug 2025 | GPAI model obligations (Chapter V), governance, penalties | Applies to OpenAI as the GPAI provider |
| 27 Jul 2026 | Digital Omnibus on AI (Regulation (EU) 2026/1744) enters into force | Amended Art. 4, 6, 50(7), 113 and others |
| 29 Jul 2026 | German implementing act (KI-MIG) enters into force. The Bundesnetzagentur becomes the main market surveillance authority, including for workers' management and critical infrastructure, and runs an AI Service Desk for SMEs ([BNetzA press release](https://www.bundesnetzagentur.de/SharedDocs/Pressemitteilungen/EN/2026/20260729_KI_VO.html)) | The supervisor the client would deal with |
| 2 Aug 2026 | General application date, including **transparency (Art. 50)** | Applies from put into service |
| 2 Dec 2026 | New Art. 5 prohibitions; end of the Art. 50(2) grace period for systems placed on the market before 2 Aug 2026 | Not relevant to this system |
| 2 Dec 2027 | High-risk obligations for Annex III systems (moved from 2 Aug 2026 by the Omnibus) | Relevant only if the intended purpose changes |
| 2 Aug 2028 | High-risk obligations for Annex I systems | Not relevant |

**Penalties for context.** Breaches of Art. 50 can be fined up to EUR 15 million or 3% of worldwide annual turnover, whichever is higher (Art. 99(4)). For SMEs, and since the Omnibus also for small mid-caps (Art. 99(6a)), the lower of the two figures applies ([Art. 99](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-99)). Whether the client counts as an SME or a small mid-cap depends on its turnover and balance sheet, not only on its headcount, which is not known for this fictional client.

## 5. Obligations and measures

The system is not high-risk, so the mandatory list is short. The voluntary measures follow from the product's design principles and are intended to keep the classification stable. In the MVP, tested on synthetic data on 2026-12-02: human approval with the comment rules, the quote check and colour in code, Presidio masking, the decision log, the held-out evaluation and the absence of person-level views. Still planned for the pilot: AI literacy training, the works agreement, root cause per flag, and a legal review. The Round 1 POC and its evaluation already check quotes and set colours in code. The evaluation also uses LangSmith traces and a held-out synthetic test set.

### Mandatory

| Obligation | Who | Measure | Status |
|---|---|---|---|
| Art. 4 AI literacy | Client as deployer (and as provider, if built in-house) | Onboarding session of about 60–90 minutes (estimate) for project managers, PMO and CEO: what the system does and does not do, how to read a citation, typical LLM errors, why `NO_EVIDENCE` is not green, how to reject with a comment. One-page guide in the tool. Training record kept. | Planned for the pilot |
| Art. 50(2) machine-readable marking (precautionary) | Provider | `ai_generated`, model and run ID on every decision-log record and export | In place in the MVP, tested (`mvp/store.py`, `mvp/tests/test_graph.py`) |
| Art. 50(1) disclosure (precautionary) | Provider | "AI-drafted, needs approval" label on every draft | In place in the MVP, tested (`mvp/views.py`, `mvp/tests/test_app.py`) |
| Keep the classification valid | Provider and deployer | Documented intended purpose and exclusions. Reassessment when the purpose, user group or data sources change | This document |

### Voluntary (Art. 95 codes of conduct encourage this for non-high-risk systems)

| Measure | Keeps which risk under control |
|---|---|
| No person-level scores, rankings or aggregations in the code or dashboard | Drift into Annex III point 4(b) |
| Root cause shown with each flag (for example grid operator, authority, supplier) | Red flags used to blame a person |
| Works agreement (Betriebsvereinbarung) before the pilot where there is a works council, because co-determination under § 87(1) no. 6 BetrVG can apply to tools capable of monitoring workers | Employment law and trust |
| Human approval on every status; rejections need a comment | Automation bias, wrong statuses reaching the CEO |
| "No evidence, no colour": quote checked word for word by code | Hallucinated facts |
| RAG colour and deadlines calculated in tested code, not by the LLM | Non-reproducible results |
| Personal data masked with Presidio before LLM calls (in place, tested on synthetic data) | Data protection (see the [GDPR documentation](gdpr_documentation.md)) |
| LangSmith traces and a decision log | Traceability and audit |
| Held-out evaluation set with red-flag recall as the primary metric | Undetected drop in quality |

## 6. Conformity assessment summary

**Is a conformity assessment required?** No. Art. 43 conformity assessment, CE marking, the EU declaration of conformity and registration apply to high-risk systems. This system is classified as minimal risk.

**Why this summary still exists.** The client's CEO asked for a system that is not a black box. A voluntary self-assessment against the high-risk requirements in Chapter III, Section 2 shows how far the planned design goes and what would be missing if the classification changed. It follows the logic of internal control (Annex VI), which is the procedure for most Annex III systems.

| Requirement (high-risk) | Article | MVP design and documentation (built 2026-12-02, synthetic data) | Gap if it became high-risk |
|---|---|---|---|
| Risk management system | 9 | Risk matrix in the ROI and risk assessment; intended purpose and misuse documented here | Formal, lifecycle-wide risk management process with owners and review dates |
| Data and data governance | 10 | Synthetic data labelled by origin; dev and held-out test split; injection and false-alarm scenarios | Bias examination and data quality criteria on real client data |
| Technical documentation | 11, Annex IV | Outline in section 7; existing and planned files are intended to cover most headings | Complete Annex IV file (simplified form available to SMEs and small mid-caps after the Omnibus) |
| Record-keeping (logs) | 12 | SQLite decision log with source, quote, model, decision, reviewer and time (`mvp/store.py`); LangSmith traces of evaluation runs on synthetic data | Automatic logging over the full lifetime, retention period defined (deployers keep logs at least six months, Art. 26(6)) |
| Transparency and instructions for use | 13 | About page in the UI; documentation of limits | Formal instructions for use with accuracy levels and known limitations |
| Human oversight | 14 | LangGraph interrupt; approve or reject, rejection needs a comment; `NO_EVIDENCE` instead of a guess | Documented oversight roles and authority to stop the system |
| Accuracy, robustness, cybersecurity | 15 | Red-flag recall and precision on held-out synthetic data; retries, circuit breaker, budget limit; deterministic defence against prompt injection | Accuracy declared in the instructions; robustness tested on real documents; security review |
| Quality management system | 17 | Decision log, review of file lists before each commit, tests | Written QMS (proportionate form for SMEs and small mid-caps) |
| Post-market monitoring | 72 | Pilot KPIs and rejection rate to be tracked | Monitoring plan, serious incident reporting (Art. 73) |

**Conclusion.** Under this working classification, no conformity assessment is needed before deployment, but the Art. 4 measure (planned for the pilot) and the Art. 50 measures (in place in the MVP) must be in place. The MVP addresses parts of Articles 12 to 15. Checked on synthetic data on 2026-12-02 and 2026-12-03:

- Art. 12 record-keeping: every decision is stored with source, quote, model, run ID and `ai_generated`, and invalid decisions are refused by the database (`mvp/store.py`; tests in `mvp/tests/test_graph.py`).
- Art. 13 transparency: About page and the "AI-drafted, needs approval" label (`mvp/app_pages/about.py`, `mvp/tests/test_app.py`); instructions and limits in [`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md).
- Art. 14 human oversight: the workflow stops for every draft; rejecting, or approving a RED status, needs a comment (`mvp/graph.py`, `mvp/tests/test_graph.py`, `mvp/tests/test_app.py`).
- Art. 15 accuracy and robustness: held-out synthetic test split with red recall 1.0 (9 of 9) and red precision 0.9, injection cases resisted (`mvp/results/evaluation_test_synthetic.json`); retries, circuit breaker, fallback model and budget limit (`mvp/llm.py`, `mvp/tests/test_llm.py`).

These checks use synthetic data only. Testing on real documents, a security review, and Art. 4 training are not done. The main gaps for a high-risk scenario are formal processes (risk management, QMS, monitoring plan) and testing on real data. These are not required today and should not be presented as done.

**Statement for the client:** once the remaining planned measures (Art. 4 training, works agreement, legal review) are in place and checked, the system will be *prepared* for the obligations that apply to it. This document does not claim full compliance, and a lawyer should confirm the classification before the pilot.

## 7. Technical documentation outline

This outline follows the nine headings of [Annex IV](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-4). For a minimal-risk system it is good practice, not a legal duty. It points to the files that exist in this repository. Headings without a file are marked "pilot".

1. **General description of the AI system**
   1.1 Intended purpose, provider, version and date: section 1 of this document; [`use_case_definition.md`](../use_case_definition.md); [`docs/strategic_plan.md`](strategic_plan.md)
   1.2 Interaction with other software: OpenAI API, LangSmith, local API, n8n POC, Tableau ([`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md))
   1.3 Deployment forms and hardware requirements: local installation, Python version and model downloads ([`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md), "Install and run"). Hosted deployment: pilot
   1.4 User interface description: [`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md) and the Streamlit pages in `mvp/app_pages/`
   1.5 Instructions for use: [`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md) and the About page (`mvp/app_pages/about.py`)
2. **Detailed description of the elements and the development process**
   2.1 Architecture: LangGraph nodes, retrieval, Presidio, rules, human review ([`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md), diagram; `mvp/graph.py`)
   2.2 Design choices: rules in code, "no evidence, no colour", human approval ([`docs/DECISIONS.md`](DECISIONS.md))
   2.3 Model choice and its rationale, including the replacement of `gpt-4o-mini` ([`docs/DECISIONS.md`](DECISIONS.md), 2026-12-02; `mvp/results/evaluation_dev_synthetic.json`)
   2.4 Data: synthetic corpus v1 and v2, MaStR extract, labelling and split ([`data/README.md`](../data/README.md)); personal data ([`docs/gdpr_documentation.md`](gdpr_documentation.md))
   2.5 Human oversight design: interrupt, comment rules and the decision log schema (`mvp/graph.py`, `mvp/store.py`)
   2.6 Validation and testing: Round 1 LangSmith evaluation (`langsmith/`); MVP unit and interface tests (`mvp/tests/`); MVP evaluation, retrieval and redaction checks (`mvp/results/`)
   2.7 Cybersecurity measures: prompt-injection defence and tests (`mvp/rules.py`, `mvp/tests/test_letters.py`), secrets handling (`.env.example`, `.gitignore`), API key on the endpoint (`mvp/api.py`). Security review: pilot
3. **Monitoring, functioning and control**
   3.1 Capabilities and limitations, including that results on synthetic data do not prove business value ([`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md), "Known limits")
   3.2 Foreseeable unintended outcomes and misuse (person-level evaluation): step 5b in section 3 of this document; [`docs/gdpr_documentation.md`](gdpr_documentation.md), section 6
   3.3 Human oversight measures and input data specifications: accepted letter formats and limits (`mvp/letters.py`; [`mvp/mvp_documentation.md`](../mvp/mvp_documentation.md), "Error handling")
4. **Appropriateness of performance metrics**: red-flag recall ≥ 0.9 and precision ≥ 0.6 as starting pilot targets (estimate), and why recall comes first; measured results in `mvp/results/`
5. **Risk management**: link to [`roi_risk_assessment.md`](roi_risk_assessment.md) and section 5 of this document
6. **Changes over the lifecycle**: model and prompt changes in [`docs/DECISIONS.md`](DECISIONS.md) and the Git history; prompts tuned on the dev set only, never the held-out set. A formal changelog: pilot
7. **Standards applied**: none harmonised yet; internal rules listed instead
8. **EU declaration of conformity**: not applicable (not high-risk)
9. **Post-market monitoring**: pilot (KPIs, rejection rate per week, recall on newly labelled cases, trigger for reassessment)

## 8. Limitations and open points

| Point | Label | Next step |
|---|---|---|
| The Art. 50(2) exception for assistive functions has no settled interpretation. Our reading could be too strict or too lenient. | Assumption | Check the Commission guidelines on Art. 50 and ask a lawyer before the pilot. |
| The point 4(b) analysis depends on how the client really uses the output. | Assumption | Write the exclusion into the pilot agreement and into the works agreement. |
| Annex III and Recital 57 were read in the 2024 version shown on the Service Desk. We found no sign that the Omnibus changed points 2 or 4, but did not check the amending act line by line. | Not verified | Check the consolidated text on EUR-Lex. |
| Whether the client is an SME or a small mid-cap depends on turnover and balance sheet figures that the fictional profile does not give. | Unknown | Not needed for the minimal-risk case. |
| The Commission's guidance on the Art. 6 high-risk classification was still a draft in November 2026 (secondary source). | Not verified | Recheck before the pilot. |
| This document covers the AI Act only. Personal data is covered in the [GDPR documentation](gdpr_documentation.md). | | |

## 9. Cross-check with an external compliance checker

The [EU AI Act Compliance Checker](https://artificialintelligenceact.eu/assessment/eu-ai-act-compliance-checker/) by the Future of Life Institute was run on 2026-12-02 as an independent check of steps 1–7. The tool is not official and not legal advice. It says it uses the Official Journal text of 13 June 2024. Its latest changelog entry is from July 2025, so it does not reflect the Digital Omnibus (Regulation (EU) 2026/1744).

### Answers given

| Checker question | Answer | Reference in this document |
|---|---|---|
| Entity type | Provider (the client builds the system or has it built and uses it under its own name) | Section 2 |
| Downstream modifications (Art. 25) | None of the above | Section 2 |
| Annex I, Sections A and B | None of the above | Step 4 |
| Annex III areas | None of the above | Step 5 |
| Scope (Art. 2) | Putting an AI system into service in the EU | Step 2 |
| Excluded systems (Art. 2) | None of the above | Step 2 |
| Prohibited practices (Art. 5) | None of the above | Step 3 |
| Transparency (Art. 50) | Generating synthetic text content (not "interacting directly with people") | Step 6 |

### Result

The checker returned two obligations:

1. **Transparency, synthetic content (Art. 50(2)):** mark outputs in a machine-readable format and make them detectable as AI-generated. The checker repeats the exception for systems that perform "an assistive function for standard editing".
2. **AI literacy (Art. 4).**

It returned no high-risk, prohibited or GPAI obligations. This matches the working classification in the result of section 3: not high-risk, with Art. 4 and Art. 50(2) measures.

A screenshot of the result is in `docs/screenshots/ai_act_checker_result.jpg`.

### Sensitivity test: Annex III point 4

To test the borderline case in step 5b, the Annex III answer was changed to "Employment, workers management" and the Art. 6(3) question was answered "No significant risk". The checker then did not return high-risk obligations, but required the provider to:

- register the system in the EU database before it is put into service (Art. 49(2)), and
- document the assessment and provide it to the national competent authority on request (Art. 6(4)).

It also warned that a misclassified system becomes subject to the high-risk requirements and possible fines. This is the fallback route described in step 5b. It shows why the exclusion of person-level evaluation must stay a design rule: if the intended purpose moves into point 4, the system gains registration and documentation duties at least, or the full high-risk regime if Art. 6(3) does not apply.

### Where the checker and this document differ

| Point | Checker | This document | Why |
|---|---|---|---|
| Art. 4 wording | "Ensure a sufficient level of AI literacy" | "Take measures to support the development of AI literacy" | The Omnibus softened Art. 4. The checker uses the 2024 text. |
| Art. 50(1) "obvious" exception | Not asked | Considered: the exception most likely applies | The checker asks only whether the system interacts with people. We still label drafts as a precaution. |
| Critical infrastructure carve-out (Art. 6(1a)) | Not reflected | Used in step 5a | Added by the Omnibus |
| Application dates | 2024 timeline | Annex III obligations from 2 December 2027 | Changed by the Omnibus |

None of these differences changes the result. They confirm that a checker built on the 2024 text is useful as a cross-check, but cannot replace a reading of the current consolidated text.

## Sources

All checked on 2026-11-30.

- AI Act consolidated text as at 27 July 2026, AI Act Service Desk: [Art. 3](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-3), [Art. 4](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-4), [Art. 6](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-6), [Art. 25](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-25), [Art. 50](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50), [Art. 95](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-95), [Art. 99](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-99), [Art. 113](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-113), [Annex III](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3), [Annex IV](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-4), [Recital 57](https://ai-act-service-desk.ec.europa.eu/en/ai-act/recital-57)
- European Commission, AI Act Service Desk, [critical infrastructure guidance](https://ai-act-service-desk.ec.europa.eu/en/critical-infrastructure)
- [Regulation (EU) 2026/1744](https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=OJ%3AL_202601744) (Digital Omnibus on AI), Official Journal L, 24 July 2026
- Bundesnetzagentur, [press release on the KI-MIG](https://www.bundesnetzagentur.de/SharedDocs/Pressemitteilungen/EN/2026/20260729_KI_VO.html), 29 July 2026
- Secondary summaries of the Omnibus: [Passas](https://passas.io/en/blog/digital-omnibus-ai-act-final-text), [Praxikon](https://www.praxikon.com/en/posts/digital-omnibus-high-risk-postponement-december-2027)
- Works council point: see `docs/DECISIONS.md` (Taylor Wessing and CMS sources)
- Future of Life Institute, [EU AI Act Compliance Checker](https://artificialintelligenceact.eu/assessment/eu-ai-act-compliance-checker/), run on 2026-12-02 (unofficial; based on the 2024 text)
