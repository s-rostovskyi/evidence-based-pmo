# Project status

**Last updated:** 2026-11-30

**Current milestone:** Round 1, due 2026-11-30 before 18:00

**Summary:** The Round 1 work is in the repository, except for the LangSmith trace screenshots.

## Done

- **Data:** 1,590 real MaStR units and 24 synthetic projects, with labels and documentation.
- **Research:** sector research, opportunities and risks, and three use cases.
- **Dashboard:** a Tableau workbook with seven metrics, a screenshot and documentation. It opens in Tableau Public 2026.3.
- **n8n POC:** an exported workflow and documentation. A normal run and a run with an invalid API key were both tested from the command line.
- **LangSmith:** two datasets and two traced evaluation runs. On the 16 held-out synthetic cases, the AI found 7 of 7 truly red projects and raised 1 false alarm.
- **Costs and timeline:** estimates with assumptions and sources. The base case breaks even about 30 months after roll-out.
- **Project files:** README, requirements, environment template, decision log and project rules.

## Next

### Round 1

- [ ] Add LangSmith trace screenshots showing input, output, time and cost. Remove any personal or account details first.
- [ ] Optional: add an n8n canvas screenshot and a Tableau Public link.
- [ ] Complete the submission record.

### After the Round 1 review

- [ ] Write `feedback/round1_decision.md`.
- [ ] Choose a replacement for `gpt-4o-mini` and evaluate it.
- [ ] Create harder synthetic documents and a new held-out test set.
- [ ] Build the MVP approval step and decision log.
- [ ] Prepare the ROI and risk, compliance, and deployment documents.

## Blockers

LangSmith trace screenshots require an account owner to sign in to LangSmith in the browser.

## Checks completed

| Check | Result |
|---|---|
| Does MaStR include a planned commissioning date? | Yes. All 1,590 units in the extract have one. A passed date does not prove a delay. |
| How large is the extract? | 1,590 rows. The CSV file is about 160 KB. |
| Is the 72% reporting figure in Wellingtone's own material? | Yes. It is in [Wellingtone's 2026 press release](https://pmworldlibrary.net/wp-content/uploads/2026/03/260316-Wellingtone-state-of-PM-2026-press-release.pdf). |
| What triggers the § 55(2) EEG penalty? | For first-segment solar, the cancellation of more than 5% of an award's bid volume. The penalty is based on the cancelled volume. |

## Open checks

| Check | Why it matters |
|---|---|
| When does the 24-month period in [§ 37e EEG](https://www.gesetze-im-internet.de/eeg_2014/__37e.html) start, and which projects does it cover? | The section does not state a start date. A legal expert must confirm this before the rule is used for real projects. |
| Which penalty rule applies to each real project? | The rule for first-segment solar awards must not be applied to other projects, including stand-alone batteries. |
| Does the EU AI Act assessment match the current consolidated text, including Art. 4? | Confirm this before preparing the compliance documents. |
| How much do Tableau licences cost? | The pricing page was not accessible, so the cost estimate does not include them. |
| How much reporting time does the tool save? | The business case depends on this. The pilot must measure it. |
