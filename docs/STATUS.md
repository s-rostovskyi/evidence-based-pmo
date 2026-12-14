# Project status

**Last updated:** 2026-12-14

**Current milestone:** Capstone completed (v1.0-capstone). Development continues: Phase 2, pilot-ready build (non-commercial).

**Summary:** The review app works end to end on synthetic data: evidence rules, LLM extraction, personal data redaction, retrieval, the review workflow with a decision log, the CEO report, a local API, a read-only MCP server and a LangSmith evaluation. All of it is tested on the synthetic corpus v2 (30 projects, 216 documents). Phase 2 moves the app towards a real working state with public data and minimal synthetic data, without a client, real company data or interviews. The first steps are a deadline calculator based on the law text and a portfolio built from public award and registry data. The full capstone record is in [docs/history/STATUS_capstone.md](history/STATUS_capstone.md).

## Phase 2 roadmap

The order is not final.

- [ ] **EEG 2027:** check the new law text for realisation deadlines and penalties of solar awards. Today no code computes a deadline: each synthetic project has an invented deadline ([data/README.md](../data/README.md)), and the rules only compare dates with it. Phase 2 needs a small deadline calculator (award date + realisation period of the law version that applies to that award), with the source of each period.
- [ ] **Real portfolio from public data:** BNetzA award lists and MaStR (personal data removed), with deadlines from the calculator in step 1. The letters stay synthetic and are labelled so.
- [ ] **Public demo with cached results** (no API key needed to look around).
- [ ] **Real mailbox ingestion** on a test mailbox (Gmail/IMAP or a free Entra tenant), read-only.
- [ ] **CI:** offline test run on every push.

## Carried over from the capstone (open items)

- [ ] Store the daily budget so that a restart does not reset it.
- [ ] LangSmith tracing: evaluation runs on synthetic data are traced (top-level runs with pseudonymised text only). The app and API keep tracing off, because the output of `load_project` holds the original documents. For real data, limit traces to redacted LLM calls (pilot measure, see the GDPR documentation).
- [ ] Before real use, check redaction on pilot data, including names without a signature and IBANs.
- [ ] Before real use, add sign-in for reviewers, and set how long to keep checkpoints and decisions. Checkpoints hold pseudonymised copies of all documents and reviewer names, and no code deletes them yet.
- [ ] Before the pilot, complete the GDPR open points: DPAs and the LangSmith product-improvement opt-out, EU data residency or Zero Data Retention with OpenAI, a transfer impact assessment, privacy notices, a works agreement and DPO review.
- [ ] For the pilot, store a reviewer ID from the company's single sign-on instead of a free-text name in the decision log. The ID-to-name mapping stays in the identity or HR system, and erasure removes it, so the log stays append-only.
- [ ] Before publishing the export to Tableau Public, check the quotes and rationale for personal data.

## Blockers

None.

## Open checks

| Check | Why it matters |
|---|---|
| Does EEG 2027 change realisation deadlines or penalties for solar awards? | A deadline calculator (roadmap step 1) needs the period that applies to each award date. Bundestag passed EEG 2027 on 2026-12-10; Bundesrat vote 2026-12-18; state-aid parts need EU approval. |
| When does the 24-month period in [§ 37e EEG](https://www.gesetze-im-internet.de/eeg_2014/__37e.html) start, and which projects does it cover? | The section does not state a start date. A legal expert must confirm this before the rule is used for real projects. |
| Which penalty rule applies to each real project? | The rule for first-segment solar awards must not be applied to other projects, including stand-alone batteries. |
| Does the EU AI Act assessment match the current legal text? | The draft uses the consolidated text as at 27 July 2026. Its section 8 lists the points that still need checking. A lawyer must review it before a pilot with real data. |
| Are the Tableau licence prices still current? | The ROI draft includes EUR 120 per month. It uses [Tableau's listed USD prices](https://www.tableau.com/pricing/cloud) and assumes USD 1 = EUR 1. Recheck the prices before any purchase. |
| Can the project manager catch what the rules miss? | The rules match words, not meaning. They can accept a cancelled date, the wrong date in a sentence with several dates, or a number of days for paperwork. They can also miss a newer e-mail that uses none of the listed words. Any of these could show a red project as green, so the review must include green statuses. |
| Does the date check see a qualifier near the quote? | Since 2026-12-08 the date check reads the quoted sentence and the one after it. A qualifier two sentences away, or in words that are not in the lists, is still not seen by the rules; the extraction model and the project manager must catch it. Test cases: mvp/tests/data/neighbour_sentence_synthetic.json. |
| How much reporting time does the tool save? | The business case depends on this. The pilot must measure it. |
