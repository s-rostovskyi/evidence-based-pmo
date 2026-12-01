# Dashboard documentation

**Audience:** the CEO of a solar and battery storage developer. **Question:** which projects need attention, and what is the evidence?

View the dashboard on [Tableau Public](https://public.tableau.com/views/Evidence-BasedPMO/Evidence-BasedPMO), or open [dashboard.twbx](dashboard.twbx) in Tableau. The workbook was tested in Tableau Public 2026.3, and the data is included in the file.

![Dashboard](dashboard_screenshot.png)

## Key insight

**A planned date alone is not enough to judge a project's status.** In the real registry data, 534 of 1,590 planned units (34%) have passed their planned commissioning date. Together they have a capacity of 3.6 GW out of 21.8 GW. This does not prove that they are late, because registry entries may be out of date. Each date needs to be checked against evidence.

The **synthetic** portfolio shows how the product would help. Teams reported 2 of 24 projects as red, while the AI and the status rules flagged 12. Of those 12 flags, 10 were real risks and 2 were false alarms, so a project manager (PM) must check each flag.

## Market context

The **real** registry extract covers 21.8 GW of planned capacity across Germany: 13.1 GW of battery storage and 8.8 GW of solar. The figures are rounded, so the parts do not add up exactly. This is background information and is not shown as a chart.

## Metrics

| # | Metric | Data | Why it matters to the CEO |
|---|---|---|---|
| 1 | Share of units past their planned date, Germany (%) | Real | Shows how often the planned date needs checking: 34% for battery storage and 33% for solar. |
| 2 | Capacity past its planned date in the four client states (MW) | Real market data; the choice of states is an **assumption** | Shows where dates need checking in the client's regions: 1,270 MW in total. Mecklenburg-Vorpommern is highest, with 560 MW, followed by Brandenburg (348 MW), Sachsen-Anhalt (236 MW) and Sachsen (126 MW). |
| 3 | Reported status compared with evidence status | Synthetic | Shows how many projects change status when the evidence is checked. |
| 4 | Capacity of projects reported green but flagged red (MW) | Synthetic | Shows which projects to discuss first and includes false alarms. |
| 5 | Red flags: real risks found, false alarms and missed risks | Synthetic | Shows how far the flags can be trusted and why a PM checks them. |

**Four states:** Brandenburg, Mecklenburg-Vorpommern, Sachsen-Anhalt and Sachsen are assumed to be the states where the fictional client builds. The filter applies only to chart 2, and a note below the chart states the assumption. Chart 2 includes all matching units in these states, so **the 1.3 GW is not the client's own portfolio**.

Charts 3–5 combine 8 development projects and 16 held-out test projects. They illustrate the product and are not a performance claim. The [LangSmith documentation](../langsmith/README.md) reports the test results separately.

## Data

- **Real:** Marktstammdatenregister, Bundesnetzagentur, [DL-DE-BY-2.0](https://www.govdata.de/dl-de/by-2-0). The data covers solar and battery storage units above 1 MW with the status "In Planung" (planned). It was downloaded and filtered on 2026-11-30. A unit counts as past its planned date if that date is before 2026-11-30.
- **Synthetic:** 24 invented projects, their reported statuses and the results of the two `gpt-4o-mini` evaluation runs. The thresholds that set the colours are **estimates**: red below 30 days of buffer, amber from 30 to 89 days and green from 90 days.

See the [data documentation](../data/README.md) for sources, preparation and limits. The files in `dashboard/data/` contain the data shown in the charts, with each row labelled `real` or `synthetic`.

## Limits

- The registry covers the market, not the client's own portfolio. It shows units rather than projects, and one project can contain several units.
- The registry charts use planned dates from one point in time. They do not show how those dates changed or why.
- The data is a snapshot and does not update automatically.

## Rebuild the dashboard

From the repository root, run `pip install pandas tableauhyperapi`, then `python dashboard/build_dashboard.py`. The script creates the chart data and the Tableau workbook, and prints the main figures. It stops if one of the four states is missing from the data. The chart titles contain fixed text, so check them against the printed figures whenever the data changes. The screenshot and the Tableau Public version are not updated automatically. After a change, replace the screenshot and publish the workbook again.
