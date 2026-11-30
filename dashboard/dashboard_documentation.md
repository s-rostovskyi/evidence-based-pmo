# Dashboard documentation

**Audience:** the CEO of a solar and battery storage developer. **Question:** which projects need attention, and what is the evidence?

Open [dashboard.twbx](dashboard.twbx) in Tableau. It was tested in Tableau Public 2026.3, and the data is included in the file.

![Dashboard](dashboard_screenshot.png)

## Key insight

**A planned date alone is not enough to judge a project's status.** In the real registry data, 534 of 1,590 planned units (34%) have passed their planned commissioning date. Together they have a capacity of 3.6 GW out of 21.8 GW. This does not prove that they are late, because registry entries may be out of date. Each date needs to be checked against evidence.

The **synthetic** portfolio shows how the product would help. Teams reported 2 of 24 projects as red, while the AI and the status rules flagged 12. Of those 12 flags, 10 were real risks and 2 were false alarms, so a project manager (PM) must check each flag.

## Metrics

| # | Metric | Data | Why it matters to the CEO |
|---|---|---|---|
| 1 | Planned capacity by technology (GW) | Real | Shows the size of the market: 13.1 GW of battery storage and 8.8 GW of solar. |
| 2 | Share of units past their planned date | Real | Shows how often the planned date needs checking: 34% for battery storage and 33% for solar. |
| 3 | Planned capacity by year (GW) | Real | Shows when the planned capacity is due and how much has already passed its date. |
| 4 | Capacity past its planned date, by federal state (MW) | Real | Shows where the most capacity needs checking. Bavaria is highest, with 1,010 MW. |
| 5 | Reported status compared with evidence status | Synthetic | Shows how many projects change status when the evidence is checked. |
| 6 | Capacity of projects reported green but flagged red (MW) | Synthetic | Shows which projects to discuss first and includes false alarms. |
| 7 | Red flags: real risks found, false alarms and missed risks | Synthetic | Shows how far the flags can be trusted and why a PM checks them. |

Charts 5–7 combine 8 development projects and 16 held-out test projects. They illustrate the product and are not a performance claim. The [LangSmith documentation](../langsmith/README.md) reports the test results separately.

## Data

- **Real:** Marktstammdatenregister, Bundesnetzagentur, [DL-DE-BY-2.0](https://www.govdata.de/dl-de/by-2-0). The data covers solar and battery storage units above 1 MW with the status "In Planung" (planned). It was downloaded and filtered on 2026-11-30. A unit counts as past its planned date if that date is before 2026-11-30.
- **Synthetic:** 24 invented projects, their reported statuses and the results of the two `gpt-4o-mini` evaluation runs. The thresholds that set the colours are **estimates**: red below 30 days of buffer, amber from 30 to 89 days and green from 90 days.

See the [data documentation](../data/README.md) for sources, preparation and limits. The files in `dashboard/data/` contain the data shown in the charts, with each row labelled `real` or `synthetic`.

## Limits

- The registry covers the market, not the client's own portfolio. It shows units rather than projects, and one project can contain several units.
- The registry chart shows planned dates at one point in time. It does not show how those dates changed or why.
- The data is a snapshot and does not update automatically.

## Rebuild the dashboard

From the repository root, run `pip install pandas tableauhyperapi`, then `python dashboard/build_dashboard.py`. The script creates the chart data and the Tableau workbook. The chart titles contain fixed text, so check them whenever the data changes.
