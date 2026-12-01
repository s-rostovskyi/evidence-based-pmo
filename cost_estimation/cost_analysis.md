# Cost estimate

> Round 1 estimate; updated in [docs/roi_risk_assessment.md](../docs/roi_risk_assessment.md).

This is an early planning **estimate**, not a quote. Prices were checked on 2026-11-30. VAT is not included.

## Summary

| Item | Estimate |
|---|---|
| One-time cost, from prototype to roll-out | **EUR 35,378** |
| Running cost after roll-out | **EUR 935 per month** |
| Net time value after review time, base case | **EUR 2,130 per month** |
| Break-even, base case | **About 30 months after roll-out** |

**Time saved makes or breaks the business case.** At 15 minutes saved per project each week, the project does not break even. At 45 minutes, it breaks even after about 14 months. The pilot should measure this before the company pays for a full roll-out.

## Assumptions

| Assumption | Value | Source |
|---|---|---|
| External rate | EUR 103 per hour; EUR 824 per 8-hour day | [Freelancermap 2026](https://www.freelancermap.com/market-study): average for all fields in the DACH region, not an AI-specific rate. The 8-hour day is an **estimate**. |
| Internal labour cost | EUR 39.50 per hour | [Destatis](https://www.destatis.de/EN/Themes/Labour/Labour-Costs-Non-Wage-Costs/_node.html): 2022 average for Germany, not specific to project managers (PMs). The client's actual cost may be higher. |
| Projects | 32 | **Estimate**, close to the middle of the 25–40 range |
| Project checks | About 139 per month | 32 × 52 ÷ 12 |
| External work | 34 days | **Estimate** |
| Internal project time | 80 hours | **Estimate** |
| Contingency | 15% of external work | **Estimate** |
| Time saved before review | 30 minutes per project each week | **Estimate**, to be measured in the pilot |
| PM review | 5 minutes per check | **Estimate** |
| False alarms | 2 in 24 checks, with 20 extra minutes each | The rate comes from all 24 **synthetic** cases (8 development and 16 test). The time is an **estimate**. |
| Exchange rate | USD 1 = EUR 1 | **Estimate** for simple planning, not a market rate |

## One-time cost

| Item | Calculation | Cost (EUR) |
|---|---|---|
| Prototype | 10 days × EUR 824 | 8,240 |
| Pilot setup and support | 14 days × EUR 824 | 11,536 |
| Roll-out | 10 days × EUR 824 | 8,240 |
| Internal project time | 80 hours × EUR 39.50 | 3,160 |
| Contingency | 15% × EUR 28,016 | 4,202 |
| **Total** | | **35,378** |

The client can stop after the pilot and avoid the roll-out cost.

## Running cost after roll-out

| Item | Basis | Cost per month (EUR) |
|---|---|---|
| AI calls | See below; includes 100 times the test cost | 1.50 |
| n8n Cloud Starter | [EUR 20](https://n8n.io/pricing/), billed annually, with 2,500 workflow executions per month | 20.00 |
| LangSmith Plus | One seat at [USD 39](https://www.langchain.com/pricing), with 10,000 base traces per month | 39.00 |
| App hosting | **Estimate** | 50.00 |
| Support | One day × EUR 824 (**estimate**) | 824.00 |
| **Total** | | **934.50** |

**AI calls:** the test run on **synthetic** data used an average of 434.8 input tokens and 67.6 output tokens per project. At [OpenAI's prices](https://developers.openai.com/api/docs/models/gpt-4o-mini) of USD 0.15 and USD 0.60 per million tokens, that is about USD 0.00011 per check, or USD 0.015 per month. Real documents will be longer, so the budget allows for 100 times this amount. `gpt-4o-mini` is marked as deprecated, so the replacement model's price must be checked.

The POC can use the [LangSmith Developer plan](https://www.langchain.com/pricing), which costs USD 0 and includes one seat and 5,000 base traces per month. The POC ran on a local n8n installation. The workflow now uses an n8n credential for the API key. This setup must be checked on the chosen plan before production use.

## Value of time saved

| Case | Minutes saved per project each week | Net hours per month | Net time value per month | After running cost | Break-even |
|---|---|---|---|---|---|
| Low | 15 | 19.3 | EUR 761 | −EUR 174 | Not reached |
| **Base** | **30** | **53.9** | **EUR 2,130** | **EUR 1,196** | **29.6 months** |
| High | 45 | 88.6 | EUR 3,499 | EUR 2,565 | 13.8 months |

**Base case calculation:**

1. Time saved: 32 projects × 0.5 hours × 52 ÷ 12 = 69.3 hours per month
2. PM review: 138.7 checks × 5 minutes = 11.6 hours
3. False alarms: 138.7 checks × 2 ÷ 24 × 20 minutes = 3.9 hours
4. Net time saved: 69.3 − 11.6 − 3.9 = 53.9 hours, rounded after the full calculation
5. Value: 53.9 hours × EUR 39.50 = EUR 2,130
6. Break-even: EUR 35,378 ÷ EUR 1,196 = 29.6 months

Break-even is counted from the end of the roll-out and assumes that the full saving starts then. Time saved is capacity for other work. It only reduces spending if the company also reduces costs.

## Penalties are a separate scenario

Avoided penalties are **not** included in the break-even calculation. Their expected value is:

`(probability without early warning − probability with early warning) × loss`

Both probabilities are unknown. They need client data and a pilot, so no saving is claimed. The [sector research](../research/sector_research.md) explains the EEG rules and their limits.

## Not included

- **Tableau licences:** the price could not be checked because the pricing page was not accessible. Tableau Public must not be used for confidential client data. Adding this cost would lengthen the payback period.
- Legal, data protection, works council and security reviews by external specialists
- Taxes, financing, price changes, usage above the plan limits and integration with other client systems
- The cost of using an AI model with specific hosting or data location requirements
