# LangSmith monitoring and evaluation

LangSmith records what the AI received, what it returned, how long each call took and how many tokens it used. A reviewer can trace a status back to the quoted source and the rule check. All project data is **synthetic**.

## What was tested

The evaluation script uses the same prompt, response format and status rules as the [n8n workflow](../n8n/workflow_documentation.md). It runs separately, so the traces come from the script and **not from n8n**.

There are 24 cases in [project_documents_synthetic.json](../data/project_documents_synthetic.json), and the script uploads them to LangSmith as two datasets:

- `evidence-based-pmo-synthetic-dev`: 8 cases for development
- `evidence-based-pmo-synthetic-test`: 16 held-out cases

The prompt was not changed after the `dev` run. The `test` set was then run once.

## Results

Measured on 2026-11-30 with `gpt-4o-mini`. These are measured results on **synthetic** data.

| Measure | Dev (8) | Test (16) |
|---|---|---|
| Recall: truly red projects found | 3 of 3 | 7 of 7 |
| Precision: red flags that were correct | 3 of 4 | 7 of 8 |
| Dates extracted correctly, or correctly left empty | 8 of 8 | 16 of 16 |
| Statuses that matched the documents | 8 of 8 | 16 of 16 |
| Median time per project | 2.02 s | 2.12 s |
| Mean tokens per project (input / output) | 431.8 / 64.8 | 434.8 / 67.6 |

**Cost:** about USD 0.00011 per project in the test run (estimate). This uses the mean token counts and [OpenAI's prices](https://developers.openai.com/api/docs/models/gpt-4o-mini) on 2026-11-30: USD 0.15 per million input tokens and USD 0.60 per million output tokens.

The false alarms, SYN-08 and SYN-11, were included on purpose. Their documents show red, but the scenarios say that a corrected date was given by phone. This is why a project manager must review each flag.

## Trace example

This trace shows SYN-05, a **synthetic** development case that was reported green. The AI quotes the grid operator's new date. Code then calculates 10 days of buffer and sets the status to red. The result waits for approval by a project manager.

**Input**

![Trace input for SYN-05](screenshots/trace_input.png)

**Output and reference answer**

![Trace output for SYN-05](screenshots/trace_output.png)

**Time and cost:** the AI call took 1.89 seconds, used 502 tokens and cost about USD 0.0001. The full trace took 2.00 seconds.

![Time, token use and cost for SYN-05](screenshots/trace_time_and_cost.png)

**Test run:** all 16 dates and statuses matched the documents. These two scores do not measure false alarms. SYN-11 (Project Kapok) matches its documents but is still a false alarm, because the corrected date was given by phone.

![Scores for the 16 synthetic test cases](screenshots/test_experiment.png)

The screenshots were cropped to remove account details.

## Files

| File | Content |
|---|---|
| `extraction_config.json` | Model, prompt and response format |
| `run_evaluation.py` | Creates the datasets, runs the AI, records traces and calculates results |
| `results_dev_synthetic.csv`, `results_test_synthetic.csv` | Results for each project |
| `summary_dev_synthetic.json`, `summary_test_synthetic.json` | Summary of each run |

## Run it

Set the keys in `.env`, then run this from the repository root:

```
pip install -r requirements.txt
python langsmith/run_evaluation.py dev
```

`LANGSMITH_ENDPOINT` is optional. If it is empty, the script uses LangSmith's EU endpoint. Keep the `test` set for a final check, and do not use its results to improve the prompt. If you change the cases, use new dataset names, because the script reuses existing datasets.

## Limits

- The synthetic letters use only a few sentence patterns, which also appear in both sets. Real documents will be harder, so a perfect score here does not predict real performance.
- With only seven truly red projects in the test set, the recall result is uncertain.
- These results show that the pipeline works on synthetic data. Only a pilot can show its business value.
- The EU endpoint applies to LangSmith. It does not control where OpenAI processes the data.
- LangSmith stores inputs and outputs. Before using real data, the project needs rules for data minimisation, access and retention, as well as data processing agreements with its providers.
