# Opportunities and risks

Ratings are qualitative **estimates** to be checked with the client.

## Opportunities

| Opportunity | How AI helps | Value | How to measure it |
|---|---|---|---|
| Spot deadline risks earlier | Finds new dates in reports and letters. Code compares them with the deadline. | High | Days between a new date arriving and the risk being flagged |
| Make each status traceable | Adds the source and an exact quote. Code checks that the quote exists. | High | Share of statuses with a verified source |
| Spend less time preparing reports | Drafts a status for the project manager (PM) to review. | Medium | Minutes per project each week, including review time |
| Compare projects consistently | Uses the same status rules for every project. | Medium | Number of statuses changed by the PM, with reasons |
| Show missing evidence | Returns "no evidence" instead of guessing a colour. | Medium | Number of projects without a usable date |

## Risks

| Area | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| Technical | The AI misses a later date, so a red project appears green. | Medium | High | Make recall on red flags the main measure, test on held-out cases and require PM review. |
| Technical | The AI chooses the wrong date, or misunderstands a real quote. | Medium | High | Check that the quote and date exist, show the source to the PM and test similar dates. These checks cannot confirm the meaning. |
| Technical | The AI service fails, or the model is withdrawn. OpenAI already lists `gpt-4o-mini` as [deprecated](https://developers.openai.com/api/docs/models/gpt-4o-mini). | High | Medium | Retry failed calls, return "no evidence", and evaluate a replacement model before the pilot. |
| Technical | Text inside a document tries to give the AI instructions. | Low | High | Treat documents as data, limit the response format and give the AI no tools. The evidence checks and PM review add protection but do not remove the risk. |
| Operational | An update given by phone is missing from the documents and causes a false alarm. | High | Medium | Let the PM reject the flag with a comment and record the update. Include review time in the costs. |
| Operational | PMs approve results without checking them. | Medium | High | Show the quote next to each status, train PMs and spot-check approved statuses. |
| Operational | The wrong deadline is used. | Medium | High | Have a qualified person confirm each deadline and its legal basis. |
| Regulatory | Documents contain personal data about employees, landowners or contacts. | High | High | Use only synthetic data for now. Before a pilot, complete the DPIA and data processing agreements, minimise the data, and set access and retention rules. |
| Regulatory | The tool could be used to monitor employees, which may require works council involvement. | Medium | High | Assess projects, not people. Where there is a works council, involve it early and plan an agreement before the pilot. |
| Regulatory | The intended use changes, and the initial EU AI Act assessment no longer applies. | Low | High | Record the intended use, review the assessment after changes and get legal advice. |
| Ethical | A red flag is used to blame a PM. | Medium | High | Do not rank or score people, and show external causes. |
| Business | The time saved does not cover the cost. | Medium | Medium | Measure the current effort first, set pilot targets and stop if they are not met. |

## Deliberately out of scope

- Scoring, ranking or monitoring project managers
- Publishing a status, or contacting a grid operator or authority, without human approval
- Giving legal advice, or deciding which legal deadline applies
- Controlling energy equipment or grid operations

**Initial EU AI Act view:** based on this scope, the working classification is minimal risk, with AI literacy under Art. 4 also considered. The product is not intended to be a safety component of critical infrastructure or to evaluate workers. Both points need checking against [Annex III](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3), points 2 and 4, and the current legal text. This is not a final legal assessment.
