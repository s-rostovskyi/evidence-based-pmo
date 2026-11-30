# Sector research

## Sector and company

**Sector:** solar and battery storage project development in Germany.

**Company:** a fictional developer and EPC contractor in Berlin. It is a medium-sized company (50–250 employees), with about 120–150 employees (**estimate**) and 25–40 parallel projects (**estimate**). Its working language is English (assumption).

Each project depends on outside parties, such as grid operators, permitting authorities and suppliers. Their updates arrive in emails, letters and reports. The project management office (PMO) has to combine them into one portfolio status for the CEO.

## The problem

**A reported status can look better than the evidence.** A team may report green while a letter from the grid operator already gives a later date. The CEO then finds out late, with less time to act. Because the CEO also sees AI as a black box, any AI solution must show where each status comes from.

### Grid connection delays

| Finding | Source and limits |
|---|---|
| An estimated 140 GW of renewable projects and about 130 GW of battery storage are waiting for a grid connection. About 40,000 projects are in queues. | [DUH and Germanwatch, June 2026](https://www.duh.de/presse/pressemitteilungen/pressemitteilung/verzoegerungen-beim-netzanschluss-blockieren-in-deutschland-investitionen-von-ueber-45-milliarden-euro/), based on an AFRY study for Beyond Fossil Fuels. It covers projects above 1 MW connecting to the distribution grid. Some data is estimated, and some projects already have a connection commitment. |
| Delayed investment is estimated at EUR 45 billion. | Same source. This is a modelled value that assumes only some of the projects will be built. |
| 72% of 75 planners, developers and installers gave grid operators' communication one of the two lowest grades. They also reported missed deadlines for information. | [BSW-Solar survey, reported by pv magazine, September 2025](https://www.pv-magazine.de/2025/09/11/umfrage-photovoltaik-und-speicherprojektierer-frustriert-von-netzbetreibern/). The sample is small, and the article does not describe the survey method. |

### Project reporting

| Finding | Source and limits |
|---|---|
| Only 36% of organisations mostly or always complete projects on time. | [Wellingtone press release, March 2026](https://pmworldlibrary.net/wp-content/uploads/2026/03/260316-Wellingtone-state-of-PM-2026-press-release.pdf). International and across industries, so not specific to energy or Germany. |
| 72% of project professionals spend half a day or more each month collating reports. | Same source and limits. |
| 44% are somewhat or very dissatisfied with their PMO's reporting. | Same source and limits. |

### Registry data

We analysed 1,590 **real** planned units from the [Marktstammdatenregister](https://www.marktstammdatenregister.de/MaStR) (MaStR), Germany's official energy unit registry. The data covers solar and battery storage units above 1 MW on 2026-11-30.

| Measure | Solar | Battery storage | Total |
|---|---|---|---|
| Planned units | 848 | 742 | 1,590 |
| Planned capacity | 8.8 GW | 13.1 GW | 21.8 GW |
| Units past their planned commissioning date | 282 (33%) | 252 (34%) | 534 (34%) |
| Capacity of those units | 2.2 GW | 1.4 GW | 3.6 GW |

Totals may not add up because of rounding. **A passed date does not prove a delay**, because the entry may be out of date. This shows why dates need to be checked against evidence. MaStR and the grid queue study count different things, so their capacity figures should not be compared directly.

### Possible financial impact

Missing a deadline can be costly for solar projects that won an EEG tender in the first segment:

- **Award:** it expires to the extent that the installations are not commissioned within 24 months ([§ 37e EEG](https://www.gesetze-im-internet.de/eeg_2014/__37e.html)). The section does not state when this period starts. A separate 26-month deadline for the payment entitlement application runs from the public announcement of the award.
- **Penalty:** it can apply when more than 5% of an award's bid volume is cancelled. It is the cancelled volume multiplied by EUR 50/kW, or EUR 25/kW for bidders with the reduced security under § 37a ([§ 55(2) EEG](https://www.gesetze-im-internet.de/eeg_2014/__55.html)).

**Example (estimate):** if all 20 MW of an award were cancelled, the penalty would be 20,000 kW × EUR 50/kW = EUR 1 million. This shows a possible loss, not an expected saving. The rule does not apply to every project, and the solar rules above must not be applied to stand-alone batteries. A legal expert must check the scope and start date for each project. This is not legal advice.

## What this means for the product

AI cannot make a grid operator respond faster. It can help the PMO find new dates earlier, compare them with deadlines and show the source. This gives the project manager more time to act.

The business case is based on reporting time saved. Possible penalties are kept separate because their probability is unknown.

## Data used

| Data | Label | Use |
|---|---|---|
| MaStR extract | **Real** | Market overview and planned dates |
| 24 projects and their documents | **Synthetic** | n8n workflow, AI evaluation and part of the dashboard |
| Company profile, status thresholds and business assumptions | **Estimate** | Scope, status rules and cost calculation |

MaStR does not contain internal project reports or grid operator correspondence, so those documents are synthetic. See the [data documentation](../data/README.md) for the licence, preparation steps and limits.

## Questions for the client

- How long does each project's weekly report take today?
- How often does new evidence change a reported status, and how late is it found?
- Which projects have legal or contractual deadlines, and who confirms them?
- Where are updates stored, and how many arrive by phone?
