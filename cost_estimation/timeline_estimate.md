# Timeline estimate

All durations and targets are **estimates**. From prototype to roll-out, the plan takes about 17–19 weeks if approvals arrive on time.

| Phase | Duration | Work | Result |
|---|---|---|---|
| 1. Prototype | 2 weeks | Build the AI status check, status rules and project manager (PM) approval step. Choose and test a replacement AI model. | Working prototype on synthetic data |
| 2. Pilot preparation | 2–4 weeks | Measure current reporting time and confirm deadlines. Complete the data protection and security checks, involve the works council where there is one, and train users. | Approval to use real data, or a decision not to continue |
| 3. Pilot | 8 weeks | Use the tool every week on 5–8 projects alongside the current reporting process. | Measured quality, time saved and user feedback |
| 4. Decision | 1 week | Compare the results with the targets and update the business case. | Decision to roll out, change or stop |
| 5. Roll-out | 4 weeks | Add the other projects in groups, train users, and set up support and monitoring. | Tool in use across the portfolio |

The external effort is 10 days for the prototype, 14 days for pilot preparation, the pilot and the decision, and 10 days for the roll-out. See the [ROI and risk assessment](../docs/roi_risk_assessment.md), which updates the [Round 1 cost estimate](cost_analysis.md).

## Pilot targets

| Measure | Target |
|---|---|
| Recall: truly red projects found | At least 0.9 |
| Precision: red flags that are correct | At least 0.6 |
| Statuses with a colour that have a verified source and quote | 100% |
| Statuses reviewed by a PM before they reach the CEO | 100% |
| Reporting time saved before PM review | At least 30 minutes per project each week, compared with the baseline measured before the pilot. The base case in the ROI assessment is 20 minutes. |
| Time spent on PM review and false alarms | Measured and included in the updated business case |

The time thresholds below come from the [ROI and risk assessment](../docs/roi_risk_assessment.md).

**Roll out** only if the pilot meets these targets, including at least 30 minutes saved, the updated business case is acceptable, and there are no unresolved legal, data protection or security issues.

**Change before roll-out** if the pilot saves at least 20 but less than 30 minutes. Reduce support costs, add other reports to the scope, or roll out only if the CEO accepts the insurance-value argument in the ROI assessment. Recalculate the business case.

**Change or extend the pilot** if it has too few truly red projects to judge recall. A pilot with 5–8 projects may not have enough. Past cases can also be tested if the company is permitted to use them.

**Stop** if the pilot saves less than 20 minutes, or if serious risks cannot be controlled.

## What could change the timeline

- A data protection review or works council agreement may take longer than the 2–4 weeks allowed for preparation. The pilot must not use real data until the required steps are complete.
- Access to documents, different file formats or unclear deadlines could add work.
- If the replacement AI model does not meet the targets on synthetic data, another model must be tested before the pilot.
- The current POC is only a starting point. It has no approval screen, decision log or connection to client systems.
