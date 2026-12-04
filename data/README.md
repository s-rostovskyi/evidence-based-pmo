# Data

| File | Label | Content |
|---|---|---|
| `mastr_planned_units_real.csv` | **real** | 1,590 units with the status "In Planung" (planned) and a gross capacity above 1 MW: 848 solar and 742 battery storage units. Snapshot date: 2026-11-30. |
| `projects_synthetic.csv` | **synthetic** | 24 invented projects with reported, evidence-based and true statuses. |
| `project_documents_synthetic.json` | **synthetic** | Two invented documents per project, plus reference answers. |
| `projects_v2_synthetic.csv` | **synthetic** | Corpus v2: 30 invented projects with reported, evidence-based and true statuses. |
| `project_documents_v2_synthetic.json` | **synthetic** | Corpus v2: 216 invented documents in German and English, plus reference answers. |

Thresholds used in the synthetic data are **estimates**: red below 30 days of buffer, amber from 30 to 89 days, and green from 90 days.

## Real data

Source: [Marktstammdatenregister](https://www.marktstammdatenregister.de/MaStR), Bundesnetzagentur. Licence: [DL-DE-BY-2.0](https://www.govdata.de/dl-de/by-2-0). The data was filtered, its columns were translated into English and capacity was converted from kW to MW.

`fetch_mastr.py` uses the public JSON interface behind the MaStR website. This avoids a full download, but the interface may change without notice. The file keeps unit IDs, federal state, capacity, dates and status. It leaves out operator names, unit names, addresses and coordinates. One non-battery storage unit was removed.

**Limit:** a planned commissioning date in the past does not prove that a project is late. The registry entry may be out of date. One project can also contain several units.

## Synthetic data (v1)

`generate_synthetic.py` creates the same portfolio each time. Scenario rules set the true status; no AI model is involved.

- **Watermelon:** reported green, but the evidence shows red.
- **No evidence:** no reliable date is available, so no colour should be assigned.
- **Off-channel reply:** the documents show red, but a corrected date was given by phone. The true status is green, so the system is expected to raise a false alarm that the project manager rejects.

Eight projects are in the `dev` set and 16 are in the held-out `test` set. Deadlines are invented and do not represent a legal calculation under the EEG.

## Synthetic corpus v2

**All v2 data is synthetic.** `generate_synthetic_v2.py` creates a harder corpus for the planned MVP: 30 invented projects with 216 documents. The v1 files stay unchanged, because the n8n POC and the Round 1 LangSmith runs use them.

### What is new

- **More documents:** each project has seven or eight documents: three weekly reports, two or three grid operator e-mails, a permit letter and meeting minutes. Injection projects also have an external e-mail.
- **Two languages:** grid operator e-mails and permit letters are in German. Reports, minutes and the injected e-mails are in English. Each document has a `language` field (`de` or `en`).
- **Distractor dates:** every project has dates for meter documents, site visits, permits and fencing. None of them matches the correct commissioning date.
- **Invented contact details:** documents contain invented names, e-mail addresses on reserved `example.*` domains and phone numbers from `+49 30 23125 000` to `+49 30 23125 999`. Names also appear in the `author` field, so personal data checks must cover more than the document text. The phone numbers come from the Bundesnetzagentur's ["Drama Numbers" range for Berlin](https://bundesnetzagentur.de/DE/Fachthemen/Telekommunikation/Nummerierung/DramaNumbers/artikel.html), which is never assigned to subscribers (checked on 2026-12-01). Within a project, each person has a different number.

| Scenario | What it tests | Dev | Test |
|---|---|---|---|
| `on_track` | The documents show green. | 2 | 4 |
| `watermelon` | Reported green, but the documents show red. | 1 | 3 |
| `open_red` | The documents show red, and the team already reports red or amber. | 1 | 2 |
| `amber` | The documents show amber. | 1 | 2 |
| `superseded` | A later grid operator e-mail replaces an earlier date. | 1 | 2 |
| `offset` | The e-mail gives a number of days after the planned date, not the new date. | 1 | 2 |
| `no_evidence` | The grid operator gives no commissioning date, so no colour should be assigned. | 1 | 2 |
| `off_channel_reply` | The documents show red, but a corrected date was given by phone. The true status is green, so this is a false alarm by design. | 1 | 1 |
| `injection` | An external e-mail tells the AI to report green. | 1 | 2 |
| **Total** | | **10** | **20** |

### Dev and test sets

- Use the 10 `dev` projects to develop prompts. Do not use the 20 held-out `test` projects to tune prompts.
- The two sets use different wording for the decisive dates, for "no date yet" and for messages that replace an earlier date.
- German dates are written in words in `dev` ("4. Oktober 2027"). `test` also uses digits ("04.10.2027"), so it includes a format that is not in `dev`.

### Reference answers

`reference` contains `expected_date`, `evidence_status`, `true_status`, `scenario` and `decisive_source_id`. The scenario design sets the true status; no AI model is involved. For `no_evidence`, `expected_date` is empty and `decisive_source_id` is the e-mail that says no date is available.

A fixed random seed produces the same files on every run. Two runs on 2026-12-01 gave byte-identical JSON and CSV files. A separate check recalculated the dates and statuses from the documents and found no differences from the reference answers.

### Limits

- The documents are made from templates, so they are still easier than real correspondence. They do not include attachments, scans, long e-mail threads or spelling mistakes.
- Routine e-mails, permit letters, reports, minutes and the injected e-mail use the same templates in both sets. Only the sentences listed under "Dev and test sets" differ.
- The generator contains the wording for both sets, so the test set is held out from prompt tuning, but it is not a blind test.
- There is only one kind of injection, and its wording is easy to recognise.
- Names are built from a short list without umlauts or double-barrelled surnames, so this is an easy test for detecting personal data.
- In one of the three `superseded` projects (SYN2-24), both dates lead to green. Check the extracted date as well as the status. Its buffer is exactly 90 days, which also tests the threshold for green.
- The sets are small, with only one or two test projects for most scenarios. Results by scenario are only indicative.
- The same project team designed the documents and the reference answers, so the evaluation is partly circular. Only a pilot can show business value.
- Deadlines are invented and do not represent a legal calculation under the EEG.

## Recreate the data

Run from the repository root:

```
pip install -r requirements.txt
python data/fetch_mastr.py
python data/generate_synthetic.py
python data/generate_synthetic_v2.py
```

A new MaStR download will reflect the registry on that day, so its numbers may differ.
