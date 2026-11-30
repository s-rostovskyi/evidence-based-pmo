# Data

| File | Label | Content |
|---|---|---|
| `mastr_planned_units_real.csv` | **real** | 1,590 units with the status "In Planung" (planned) and a gross capacity above 1 MW: 848 solar and 742 battery storage units. Snapshot date: 2026-11-30. |
| `projects_synthetic.csv` | **synthetic** | 24 invented projects with reported, evidence-based and true statuses. |
| `project_documents_synthetic.json` | **synthetic** | Two invented documents per project, plus reference answers. |

Thresholds used in the synthetic data are **estimates**: red below 30 days of buffer, amber from 30 to 89 days, and green from 90 days.

## Real data

Source: [Marktstammdatenregister](https://www.marktstammdatenregister.de/MaStR), Bundesnetzagentur. Licence: [DL-DE-BY-2.0](https://www.govdata.de/dl-de/by-2-0). The data was filtered, its columns were translated into English and capacity was converted from kW to MW.

`fetch_mastr.py` uses the public JSON interface behind the MaStR website. This avoids a full download, but the interface may change without notice. The file keeps unit IDs, federal state, capacity, dates and status. It leaves out operator names, unit names, addresses and coordinates. One non-battery storage unit was removed.

**Limit:** a planned commissioning date in the past does not prove that a project is late. The registry entry may be out of date. One project can also contain several units.

## Synthetic data

`generate_synthetic.py` creates the same portfolio each time. Scenario rules set the true status; no AI model is involved.

- **Watermelon:** reported green, but the evidence shows red.
- **No evidence:** no reliable date is available, so no colour should be assigned.
- **Off-channel reply:** the documents show red, but a corrected date was given by phone. The true status is green, so the system is expected to raise a false alarm that the project manager rejects.

Eight projects are in the `dev` set and 16 are in the held-out `test` set. Deadlines are invented and do not represent a legal calculation under the EEG.

## Recreate the data

Run from the repository root:

```
pip install -r requirements.txt
python data/fetch_mastr.py
python data/generate_synthetic.py
```

A new MaStR download will reflect the registry on that day, so its numbers may differ.
