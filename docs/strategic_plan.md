# Strategic deployment and commercialisation plan

**Status:** draft for Round 2, prepared 2026-12-02. All figures are **estimates** unless a source is linked. Costs, ROI and pilot targets come from the [ROI and risk assessment](roi_risk_assessment.md), which is the single source of truth for numbers. This plan does not change them. The client is fictional and all project data is **synthetic**. Results on synthetic data show that the pipeline works; only a pilot can show business value.

## Summary for the CEO

| Question | Answer |
|---|---|
| What are you asked to approve now? | First a **baseline check (Gate 0)** of about **EUR 1,650** (estimate: 2 external days × EUR 824, part of the 14 pilot preparation days, so the total does not change), then an **8-week pilot** (56 days) on 6 of 32 projects, with the rest of its preparation. Spend up to the go/no-go decision: **about EUR 30,700**. |
| What happens after the pilot? | One of three outcomes, decided by rules agreed **before** the pilot: roll out, change, or stop. |
| What must the pilot show to roll out? | At least **30 minutes saved per project each week** against a measured baseline, recall on truly red projects ≥ 0.9, precision ≥ 0.6, and 100% of statuses with verified evidence and PM approval. |
| How long from contract to full use? | About **5 months** (17–19 weeks of work if approvals arrive on time). |
| Do project managers have to upload documents? | No. In the pilot the assistant reads each pilot project's shared mailbox and SharePoint folder, read-only. Managers only approve or reject the draft (section 6). |
| What does full use cost? | EUR 41,293 upfront in total (pilot included) and EUR 1,078 per month to run. |
| How is it sold? | First as a **consulting engagement** for this client. A hosted product for other developers comes later, and only if the pilot succeeds and a second client is interested. |

## 1. Where the project stands

| Phase | What it proved | Status |
|---|---|---|
| Proof of concept (POC), Round 1 | An n8n workflow can read synthetic reports and letters, find a date with a quote, and set a colour by fixed rules. | Done ([n8n](../n8n/workflow_documentation.md), [LangSmith](../langsmith/README.md)) |
| MVP, Round 2 | The same capability as a small application, with PM approval, a decision log, a CEO report and masking of personal data. | In progress ([mvp/](../mvp/)) |

**From POC to MVP in one sentence:** the POC showed that the AI can find and quote the right date; the MVP adds what a real PMO needs around it, which is human approval, a record of every decision and a report the CEO can trust.

Neither phase used real client documents. The next phases are about real use.

## 2. Phases and timeline

Months are counted from contract signature, as in the [ROI assessment](roi_risk_assessment.md#how-the-figures-are-calculated). Work durations come from the [timeline estimate](../cost_estimation/timeline_estimate.md). The example calendar assumes signature in January 2027 (**assumption**).

| Phase | Months | Example calendar | Main work | Result | Decision at the end |
|---|---|---|---|---|---|
| 1. Prototype hardening | M1 (2 weeks) | Jan 2027 | Move from the MVP to the client's environment. Replace the POC model, which is [deprecated](https://developers.openai.com/api/docs/models/gpt-4o-mini), and re-run the evaluation set. | Prototype that passes the synthetic tests in the client setup | Ready for pilot preparation? |
| 2. Pilot preparation | M1–M2 (2–4 weeks) | Jan–Feb 2027 | First step: measure today's reporting time (baseline, see Gate 0 below). Then: legal check of the EEG deadline rules. DPIA and data processing agreement. Works agreement where there is a works council. Train pilot users. | Baseline time per project; approval to use real documents | **Gate 0** after the baseline: continue or stop before the main spend. Then: use real data, yes or no |
| 3. Pilot | M3–M4 (8 weeks) | Mar–Apr 2027 | 6 projects use the tool every week **alongside** the current reporting process. | Measured time saved, recall, precision, user feedback | — |
| 4. Go/no-go | end of M4 (1 week) | end of Apr 2027 | Compare results with the targets in section 4. Update the business case. | Written decision with reasons | **Roll out, change or stop** |
| 5. Full deployment | M5 (4 weeks) | May 2027 | Add the other 26 projects in groups. Train all users. Set up support and monitoring. | Tool in use across the portfolio | — |
| 6. Operation | M6–M36 | from Jun 2027 | Weekly use, monthly quality review, quarterly time measurement. | Running service | Yearly: continue, extend or stop |
| 7. Scale (optional) | from M7 | from H2 2027 | Use cases 2 and 3 for this client. Productised service for other developers (section 8). | Second use case or second client | Only with its own business case |

**Gate 0 (baseline check, first step of phase 2).** Measure for 2–3 weeks how long each pilot PM spends per project each week on the work the tool replaces (finding the latest grid operator letter, checking it against the deadline, writing it into the status, and PMO consolidation). If that leaves no realistic room for about 30 minutes per project each week before review, stop before the main spend, unless the CEO buys the insurance argument. Gate 0 costs about EUR 1,650 (estimate: 2 external days × EUR 824) plus a few hours of PM time (estimate); these days are part of the 14 pilot preparation days, so the total of about EUR 30,700 does not change. A simple time log can need works council involvement where one exists (**assumption**).

```mermaid
gantt
    title From contract to full use (months from contract signature)
    dateFormat  YYYY-MM-DD
    axisFormat  M%m
    section Build
    Prototype hardening      :a1, 2027-01-01, 14d
    section Pilot
    Pilot preparation        :a2, 2027-01-15, 28d
    Pilot (8 weeks)          :a3, 2027-03-01, 56d
    Go/no-go decision        :milestone, m1, 2027-04-30, 0d
    section Roll-out
    Full deployment          :a4, 2027-05-01, 28d
    Full use                 :a5, 2027-06-01, 30d
```

*The chart uses the example calendar. M01 = January 2027. The gap between preparation and the pilot is a buffer for approvals such as the DPIA and the works agreement (risks R2 and R3).*

### Milestones

| # | Milestone | Month | Evidence that it is reached |
|---|---|---|---|
| M-1 | Replacement model passes the evaluation set | M1 | Recall and precision on the held-out synthetic set at or above the POC result |
| M-2 | Baseline reporting time measured | M2 | 2–4 weeks of time logs from every pilot PM |
| M-3 | Real data approved | M2 | Signed DPIA, data processing agreement, works agreement (if needed), legal note on deadline rules |
| M-4 | Pilot complete | M4 | 8 weekly cycles on 6 projects, decision log exported |
| M-5 | Go/no-go decision | M4 | Written decision by the CEO against the agreed rules |
| M-6 | All projects live | M5 | 32 of 32 projects receive a weekly status |
| M-7 | First quarterly review | M8 | Time saved re-measured, quality audit, decision on support level |

## 3. Pilot design

The pilot answers one business question: **does the tool save at least 30 minutes per project each week without missing red projects?** Everything else in the business case follows from that number ([ROI assessment](roi_risk_assessment.md#sensitivity)).

| Element | Plan | Why |
|---|---|---|
| Scope | 6 of 32 projects (planned range 5–8) | Small enough to stop cheaply, large enough to measure time |
| Project selection | Mix of solar projects with an EEG award and battery projects, at different stages, including some with active grid-operator correspondence. Not only "easy" projects. | The EEG deadline rule applies only to some projects ([decision log](DECISIONS.md)); a pilot on easy projects would overstate the benefit |
| Users | Volunteer PMs who own the selected projects, plus the PMO lead | Lowers adoption risk (O3 in the risk matrix) |
| Way of working | Parallel run: the old report continues, the tool's draft is reviewed and approved by the PM | Nothing depends on the tool until it has proved itself. It also shows how many weeks earlier the tool flags a red project than the old report. |
| Baseline | Each pilot PM logs reporting time per project for 2–4 weeks before the pilot | Without a baseline, "time saved" is an opinion |
| Time measurement | The same simple log during the pilot, including review time and time spent on false alarms | Review and false-alarm time are costs in the business case |
| Ground truth for recall | The PMO lead labels, at the end of each week, which pilot projects are truly at risk, using all information available, including information the tool did not see | Recall needs an independent answer key |
| Small-sample problem | 6 projects over 8 weeks may contain only one or two truly red projects. If so, add a replay of past correspondence from recent projects, if the DPIA allows it. | Otherwise recall cannot be judged ([timeline estimate](../cost_estimation/timeline_estimate.md)) |
| Data | Real documents only after milestone M-3. Personal data masked before any AI call. | GDPR and works council requirements come first |
| Freed time | The CEO decides **before** the pilot what freed PM time is used for | Time saved is capacity, not cash ([ROI assessment](roi_risk_assessment.md#is-20-minutes-realistic)) |

**Entry criteria for the pilot:** milestones M-1 to M-3 met, pilot users trained (Art. 4 AI literacy, see the [EU AI Act assessment](eu_ai_act_compliance.md)), and the decision rules in section 4 signed off by the CEO.

## 4. What greenlights full deployment

These targets are taken unchanged from the [ROI assessment](roi_risk_assessment.md#what-the-ceo-decides-now-a-staged-investment) and the [timeline estimate](../cost_estimation/timeline_estimate.md).

| Measure | Target to roll out |
|---|---|
| Time saved before review, against the pre-pilot baseline | ≥ 30 min per project each week |
| Recall on truly red projects | ≥ 0.9 |
| Precision on red flags | ≥ 0.6 |
| Coloured statuses with a verified source and quote | 100% |
| Statuses reviewed by a PM before reaching the CEO | 100% |
| Open legal, data protection or security issues | None |

**Decision rule** (thresholds are **estimates**):

| Pilot result | Decision |
|---|---|
| **Gate 0** (after the 2–3 week baseline): the work the tool replaces leaves no realistic room for about 30 minutes per project each week before review | **Stop before the main spend**, unless the CEO buys the insurance argument. Cost of finding out: about EUR 1,650 plus a few hours of PM time (estimate) |
| All targets met, ≥ 30 minutes saved | **Roll out** in month 5 |
| 20 to 30 minutes saved, quality targets met | **Change before roll-out:** lower the support contract, add other reports to the scope, or roll out only if the CEO accepts the insurance-value argument. Recalculate the business case first. |
| Too few truly red projects to judge recall | **Extend** the pilot or add a replay of past cases before deciding |
| Below 20 minutes saved, or a serious risk that cannot be controlled | **Stop.** Cost of finding out: about EUR 30,700 |

The rules are agreed before the pilot starts, so the result cannot be reinterpreted afterwards.

## 5. KPIs per phase

| Phase | KPI | Target | Owner |
|---|---|---|---|
| Prototype | Recall / precision on the held-out synthetic set with the replacement model | ≥ 0.9 / ≥ 0.6 | Tech lead |
| Prototype | Automated tests pass | 100% | Tech lead |
| Pilot preparation | Baseline logs complete | All pilot PMs, ≥ 2 weeks | PMO lead |
| Pilot preparation | Legal and data protection sign-offs | All in place before real data | DPO / legal |
| Pilot | The gate targets in section 4 | See section 4 | PMO lead |
| Pilot | Median PM review time per status | Tracked; a very short time is a warning sign of approval without reading (risk E1) | PMO lead |
| Pilot | Share of results with `NO_EVIDENCE`, with the reason | Tracked; falling over time as documents are filed correctly | PMO lead |
| Pilot | Earlier warning: for each truly red event, the date of the grid operator letter, the week the tool flagged it and the week the old report turned red | Reported, not a gate (too few events in 6 projects); the parallel run makes it measurable | PMO lead |
| Full deployment | Active projects with an approved status each week | ≥ 90% (estimate) | PMO lead |
| Full deployment | Recall in a monthly sample audit by the PMO | ≥ 0.9 | PMO lead |
| Full deployment | Rejection rate and logged reasons | Reviewed monthly; rules changed in code, not in the prompt. During the pilot, the PMO lead reviews every rejected RED draft in the same week. | PMO lead |
| Full deployment | Time saved, re-measured each quarter | ≥ 30 min per project each week | CEO |
| Full deployment | Running cost against budget | ≤ EUR 1,078 per month | CEO |
| Scale | Second use case or second client with its own approved business case | Yes / no at month 12 | CEO / vendor |

**Not a KPI, by design:** any measure of individual project managers. The system assesses projects, not people. Person-level metrics would move the tool towards a high-risk use under [Annex III point 4](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3) of the EU AI Act and would require the works council's agreement.

## 6. Full deployment and operation

### Target integration: how documents arrive and who signs in

This is the target design for the pilot. It is not built yet. The MVP reads synthetic documents from its own data folder, and the "Check a new letter" page is for exceptions such as a letter that arrived by post.

| Question | Pilot design | Status |
|---|---|---|
| Where do documents come from? | From where they already arrive: one shared mailbox per pilot project, which receives grid operator and authority letters by CC or a forwarding rule, and the project's SharePoint folder (minutes, grid connection offers, schedules). The reported status comes from the PM's existing weekly report. | Target design (assumption that the client uses Microsoft 365) |
| How does the assistant read them? | Through Microsoft Graph, read-only. Mail: the Mail.Read application permission, limited to the pilot mailboxes with RBAC for Applications in Exchange Online (role Application Mail.Read with a management scope). No tenant-wide Mail.Read may be granted in Microsoft Entra ID, because permissions are additive and it would remove the scope. SharePoint: Sites.Selected, which gives no access until read access is granted on a specific site. | Permissions checked against Microsoft documentation on 2026-12-07 |
| How is a document assigned to a project? | By the mailbox or folder it came from, never by guessing from the text. | Target design |
| When does it run? | Once a day before working hours, picking up only new items (delta query). Event-driven runs (Graph change notifications) need a public HTTPS endpoint and are left for after the pilot. | Target design |
| What does the PM do? | Opens the review page, checks the quote and approves or rejects. Nothing to upload or copy. This is where the measured time saving comes from. | Target design; time saving to be measured in the pilot |
| Who signs in, and how? | Company single sign-on with Microsoft Entra ID; no separate passwords. Roles come from Entra groups: PM (own projects, approve or reject), PMO lead (whole portfolio, rules and pilot metrics), CEO (CEO report only: approved statuses and coverage, no raw letters), admin / IT (connections, keys, logs). Assigning groups to an application requires Microsoft Entra ID P1 or P2 (Microsoft Learn). | Target design; the client's Entra licence is not checked |
| What is the MVP shortcut? | The reviewer types a name in the review form. This is a deliberate simplification for synthetic data. Single sign-on and roles are a precondition for real data (milestone M-3), because a decision log without verified identities proves nothing. | Known limitation |
| Where does it run? | Stage A: in the client's own Microsoft cloud tenant, EU region; the client owns and runs it. Stage B (optional, section 9): a hosted service with one separated space and one Microsoft 365 connection per client. | Stage A and B as in section 9 |

**Weak point:** letters that reach a PM's personal inbox only are invisible to the assistant. The CC or forwarding rule is agreed in pilot preparation. The CEO report's coverage line counts approval states only and does not flag a project without recent correspondence; a last-letter date per project is a pilot addition.

### Roll-out and operation

- **Roll-out in groups.** The remaining 26 projects join in about three groups over 4 weeks (**estimate**), each with a short training session for its PMs.
- **Support.** One external day per month in the base case. Lowering it to half a day after month 12 is a scenario in the ROI assessment, not a plan.
- **Monitoring.** LangSmith traces (in the limited form described in the [GDPR documentation](gdpr_documentation.md)), the decision log and the monthly sample audit. Any change of AI model must pass the evaluation set before release (risk T3).
- **Change control.** A change of purpose, users or data sources triggers a new EU AI Act check. Using the tool to evaluate staff is excluded in writing.
- **Extensions.** Use case 2 (correspondence triage) and use case 3 (steering committee briefing) from the [use cases](../research/use_cases.md) are considered only after six months of stable operation, each with its own small business case. They spread the fixed running cost over more value, which is one way to improve the ROI.

## 7. Stakeholder communication plan

| Stakeholder | What they care about | Key message | Channel and frequency | Owner |
|---|---|---|---|---|
| CEO (sponsor, decides at each gate) | Trustworthy portfolio view, cost, legal exposure | "You approve a pilot, not a roll-out. The pilot measures the one number that decides the case." | Gate meetings; one-page pilot report every 2 weeks | PMO lead |
| PMO lead (product owner) | Less consolidation work, consistent statuses | "The tool drafts, you and the PMs decide. Every colour shows its source." | Weekly pilot stand-up (15 min) | Consultant |
| Project managers (users) | Workload, being blamed for red projects, control over their status | "It assesses projects, not people. You approve or reject every draft, with a reason." | Kick-off, training, weekly feedback round, short survey at week 4 and 8 | PMO lead |
| Works council (where one exists) | Monitoring of employees, purpose limitation | "No person-level metrics. Purpose limits written into a works agreement before the pilot." | Information before preparation starts; works agreement in phase 2; report after the pilot | HR / CEO |
| Data protection officer | Personal data in letters, AI provider, transfers | "Personal data is masked before any AI call. DPIA and data processing agreement before real data." | DPIA workshop in phase 2; sign-off at M-3 | Consultant |
| Legal counsel (external) | Correct EEG deadline rules, AI Act claims | "Deadline rules are set in code and need your confirmation per award type." | Review in phase 2; on any rule change | PMO lead |
| IT / security | Access to documents, hosting, accounts | "EU hosting where available, read-only access limited to the pilot projects' mailboxes and SharePoint sites, sign-in through the company's Entra ID." | Setup in phase 1; incident channel | Tech lead |
| Finance / commercial lead | Budget, stop rule | "Spend is staged. Stopping after the pilot costs about EUR 30,700." | Budget check at each gate | CEO |

**Principles for all communication:**

- Say "earlier warning", never "faster grid connections". The tool cannot make grid operators or authorities act faster.
- Say "prepared for compliance", never "fully compliant".
- Share bad pilot news as early as good news. A stop decision is a valid result, not a failure.
- Interest and influence: the CEO and the works council have the most influence and must be managed closely; PMs have the most interest and must be involved early, because without them the tool has no inputs.

## 8. Go-to-market

### Who buys

| Role | Who | Why they buy |
|---|---|---|
| Economic buyer | CEO or COO of a solar and storage developer with roughly 25 or more parallel projects | Late discovery of delays and a portfolio view they cannot check |
| Champion and daily owner | Head of PMO or project controlling | Consolidation work every week |
| Must agree | Works council, data protection officer | Employee data and monitoring concerns |

**Ideal client profile (estimate):** a German developer or EPC contractor in the medium-sized band, with English or German as working language, many projects in the grid-connection phase and awards under the EEG tenders. The size of this market is **not known** (open check). As an indicator of how many projects carry an EEG realisation deadline, the first-segment solar tender of 1 March 2026 alone gave **268 awards** for 2,299 MW ([Bundesnetzagentur, 12 May 2026](https://www.bundesnetzagentur.de/SharedDocs/Pressemitteilungen/DE/2026/20260512_Solar1.html)). That counts awards, not companies.

**Adoption context:** about 20% of German medium-sized companies (Mittelstand) used AI in 2022–2024, and 36% of those with more than 50 employees ([KfW, 11 Feb 2026](https://www.kfw.de/%C3%9Cber-die-KfW/Newsroom/Aktuelles/Pressemitteilungen-Details_880896.html)). Most target clients will therefore be early in AI adoption, which favours a small, supervised first step over a platform sale (**assumption**).

### Channel

1. **Now: one client, direct.** A consulting engagement with the pilot client. Its result, with the client's permission, becomes the reference case.
2. **After a successful pilot: referral and events.** Direct outreach to PMO leads at similar developers, using the reference case. Industry events such as The smarter E Europe in Munich, **8–10 June 2027** ([event page](https://www.ees-europe.com/fuer-aussteller/anmeldung)), fall shortly after the earliest possible roll-out in the example calendar.
3. **Later, if demand is proven: partners.** Consultancies and owner's engineers that already support developers' project controlling (**assumption**, not tested).

### Pricing

| Stage | Price | Basis |
|---|---|---|
| Pilot and roll-out (this client) | Day rate, with a fixed-price pilot package | External days in the [ROI assessment](roi_risk_assessment.md#upfront-costs): 24 days to the go/no-go decision, 10 more for roll-out, at EUR 824 per day |
| Operation (this client) | Support retainer of 1 day per month, plus the client's own tool costs | EUR 1,078 per month in total ([ROI assessment](roi_risk_assessment.md#ongoing-costs)) |
| Productised service (scale, hypothesis) | Per active project per month, plus a one-off onboarding fee | Price must stay well below the value per project (see the check below). The exact price is **not set** and must be tested with prospective clients. |

**Value check for a per-project price** (derived from the ROI assessment, full use, EUR 45 per hour). Net means after PM review time and false alarms, but before any running or licence cost.

| Time saved per project each week | Net value per project per month |
|---|---|
| 20 minutes (base case) | about EUR 43 |
| 30 minutes (pilot target) | about EUR 76 |

A per-project price only makes sense if it leaves the client most of this value. For example, EUR 25–35 per project per month (**estimate**) would cost a 32-project client about as much as running its own instance today, but without most of the one-off build cost. This is a hypothesis for a later stage, not part of the client's business case.

### Differentiator

- **Every colour has a quote and a source.** The CEO can check any status in one click. If there is no valid evidence, there is no colour.
- **Rules in code, not in the AI.** Deadlines and colours are calculated by tested code, so the same documents always give the same result.
- **Built for this sector.** It reads German grid-operator and permit letters and checks the buffer to EEG realisation deadlines.
- **A person decides.** The project manager approves or rejects every status, and every decision is logged.

**Alternatives a client might use instead** (checked 2026-12-02, not a full market study):

| Alternative | What it does | Gap this product fills |
|---|---|---|
| Status meetings and spreadsheets | Today's process | Slow, and depends on what each PM chooses to report |
| General project management tools with AI features | Task and schedule tracking, AI summaries | Not specialised in grid letters and EEG deadlines; colours usually set by people or by the AI itself (**assumption**) |
| Development platforms for renewables, for example [dvlp.energy](https://dvlp.energy/en) | Site search, grid information and pipeline overview | Its website does not mention evidence-linked deadline monitoring (checked 2026-12-02). Could be a partner rather than a competitor. |

## 9. Commercialisation model

**Recommendation: consulting first, product later.**

| Stage | Model | Who owns the system | AI Act role | When |
|---|---|---|---|---|
| A. Now | **Consulting engagement:** fixed-price pilot, day-rate roll-out, monthly support retainer. The client runs the system for its own use. | Client | Client is provider and deployer ([EU AI Act assessment, section 2](eu_ai_act_compliance.md#2-roles-in-the-ai-value-chain)) | Months 1–36 |
| B. Later, optional | **Hosted service** for several developers: onboarding fee plus a price per active project per month | Vendor | Vendor becomes the provider; each client is a deployer | Only after a successful pilot **and** a second interested client |

**Why not a SaaS product from day one:**

- The value is not proven. The base case does not break even within 36 months for a single client ([ROI assessment](roi_risk_assessment.md#summary-for-the-ceo)). Selling a product before the pilot would sell an untested number.
- The ROI assessment shows the case works from about 56 projects at 20 minutes saved. A hosted service shared by several clients is the realistic way to reach that scale, because the build and support costs are shared. **That is the reason stage B exists, and also the reason it must wait for evidence.**
- Stage B adds obligations: the vendor becomes the AI Act provider, needs data processing agreements with every client and must separate client data. That work is only worth doing once demand is shown.

**Why not an internal tool only:** it would leave the client to carry the whole fixed cost alone, which is exactly why the base case is negative. Keeping stage B open costs nothing now.

## 10. Risks to the plan

The full risk matrix is in the [ROI assessment](roi_risk_assessment.md#risk-matrix). These are the risks that most affect the plan itself.

| Risk | Effect on the plan | Response |
|---|---|---|
| Works council or DPIA takes longer than 2–4 weeks (R3, R2) | Pilot starts later | No real data before M-3. Start the works council conversation at contract signature. |
| Too few truly red projects in the pilot | Recall cannot be judged | Replay of past cases, or extend the pilot (section 4) |
| Time saved below 30 minutes (O1) | Business case fails | Pre-agreed decision rule; stop or change |
| PMs approve without reading (E1) | Quality looks better than it is | Monthly sample audit; comment required to approve a red status and to reject any status. During the pilot, the PMO lead reviews every rejected RED draft in the same week. |
| AI model deprecated (T3) | Rework before pilot | Model change only after passing the evaluation set; planned in phase 1 |
| No second client for stage B | No scale | Stage A stands on its own; stage B is optional |

## 11. Limitations and open checks

- All timings and targets are **estimates**. Only the pilot can confirm the time saved, and that number decides the whole case.
- The example calendar assumes contract signature in January 2027; any delay moves every month.
- The market size for stage B is **not known**. Tender award counts are an indicator of projects with deadlines, not a count of potential clients.
- The per-project price for stage B is a hypothesis and has not been tested with any buyer.
- Which EEG deadline rule applies to each real project, and when the § 37e period starts, must be confirmed by a legal expert before real use ([STATUS](STATUS.md#open-checks)).
- The competitor check is a short desk review, not a market study.
- The target integration (Microsoft Graph, Entra ID single sign-on) is a design, not built or tested. It assumes the client uses Microsoft 365 and has Entra ID P1 or P2.

## Sources

- Bundesnetzagentur, results of the first-segment solar tender of 1 March 2026, press release of 12 May 2026: <https://www.bundesnetzagentur.de/SharedDocs/Pressemitteilungen/DE/2026/20260512_Solar1.html>
- KfW Research, AI use in the Mittelstand, press release of 11 February 2026: <https://www.kfw.de/%C3%9Cber-die-KfW/Newsroom/Aktuelles/Pressemitteilungen-Details_880896.html>
- The smarter E Europe 2027, dates and venue: <https://www.ees-europe.com/fuer-aussteller/anmeldung>
- dvlp.energy product page: <https://dvlp.energy/en>
- EU AI Act, Annex III: <https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3>
- OpenAI, `gpt-4o-mini` model page (deprecation notice): <https://developers.openai.com/api/docs/models/gpt-4o-mini>
- Microsoft Learn, Role Based Access Control for Applications in Exchange Online (checked 2026-12-07): <https://learn.microsoft.com/en-us/exchange/permissions-exo/application-rbac>
- Microsoft Learn, Overview of Selected Permissions in OneDrive and SharePoint (checked 2026-12-07): <https://learn.microsoft.com/en-us/graph/permissions-selected-overview>
- Microsoft Learn, Manage users and groups assignment to an application, Entra ID P1 or P2 for groups (checked 2026-12-07): <https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/assign-user-or-group-access-portal>
- Microsoft Learn, Use delta query to track changes in Microsoft Graph data (checked 2026-12-07): <https://learn.microsoft.com/en-us/graph/delta-query-overview>
- Microsoft Learn, Receive change notifications through webhooks, public HTTPS endpoint (checked 2026-12-07): <https://learn.microsoft.com/en-us/graph/change-notifications-delivery-webhooks>
- Project documents: [ROI and risk assessment](roi_risk_assessment.md), [EU AI Act assessment](eu_ai_act_compliance.md), [timeline estimate](../cost_estimation/timeline_estimate.md), [use cases](../research/use_cases.md), [decision log](DECISIONS.md)
