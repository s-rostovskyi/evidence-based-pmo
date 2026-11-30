# Use cases

All three use cases help a project management office (PMO) with 25–40 parallel projects (**estimate**). In each one, AI does one small task and a person makes the final decision.

| # | Use case | Priority | Status |
|---|---|---|---|
| 1 | Weekly project status with evidence | **First** | Working proof of concept (POC) on synthetic data |
| 2 | Grid operator and permit correspondence triage | Later | Proposal |
| 3 | Steering committee briefing draft | Later | Proposal |

## 1. Weekly project status with evidence

**Problem:** updates are spread across reports and correspondence, so a project may be reported green when a new date puts its deadline at risk.

**How it works:**

1. The AI finds the expected commissioning date, or the number of days it has moved, and quotes its source.
2. Code checks the quote, calculates the buffer before the deadline and sets the status. If there is no valid evidence, it does not assign a colour.
3. The project manager (PM) reviews the result. In the full product, the PM will be able to approve it, or reject it with a comment, before it reaches the CEO.

The POC covers steps 1 and 2 and marks every result as pending approval. Recording the PM's decision is planned for the MVP.

**Example (synthetic):** SYN-05 was reported green. The grid operator's letter gives a new date that leaves 10 days of buffer, so it is flagged red. SYN-08 is also flagged red, but this is a false alarm because a corrected date was given by phone. The PM should reject that flag.

**Pilot measures:** recall and precision of red flags, the share of statuses with verified evidence, and the net reporting time saved. The starting targets are recall of at least 0.9 and precision of at least 0.6 (**estimates**).

## 2. Grid operator and permit correspondence triage

**Problem:** important requests and deadlines can be missed in a large volume of correspondence.

**How it would work:** the AI suggests a project, topic and possible response date for each message, and quotes the relevant text. A PMO team member confirms them before a task is created. The AI does not send replies.

**Pilot measures:** share of messages sorted correctly, number of missed deadlines and time spent sorting messages.

**Main risk:** correspondence may contain personal data. Data protection measures must be in place before real messages are used.

## 3. Steering committee briefing draft

**Problem:** preparing a briefing means collecting statuses, changes and decisions from several sources.

**How it would work:** the AI drafts a short briefing using only approved statuses and their sources. The PMO lead edits and approves it.

**Pilot measures:** preparation time, number of corrections and share of statements with a source.

**Main dependency:** it needs approved, reliable statuses from use case 1.

## Why these use cases fit a medium-sized company

- **Enough repeated work:** a weekly process across 25–40 projects (**estimate**) may justify a small tool. The pilot must confirm this.
- **Small first step:** the POC is one n8n workflow. A pilot can start with document exports, without replacing existing project systems.
- **Limited team effort:** the PMO can own the process, with support from IT and data protection specialists. No in-house AI team is assumed.
- **Controlled risk:** each result stays with a person, and the pilot can be limited to 5–8 projects (**estimate**).

## Why start with use case 1

It addresses both of the CEO's main concerns: finding risks earlier and understanding how AI reached a result. Its output can be compared with known answers, and use case 3 can build on it. Use case 2 needs access to more correspondence, so it carries more data protection work.
