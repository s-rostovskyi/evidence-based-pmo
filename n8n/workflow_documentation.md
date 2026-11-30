# n8n proof of concept

**Use case:** draft a weekly project status from evidence and flag deadline risks for the project manager (PM).

The AI finds a date and quotes its source. Fixed rules in code check the quote, calculate the buffer and set the colour. Every result then waits for PM approval. All project data in this workflow is **synthetic**.

## Nodes

| # | Node | What it does |
|---|---|---|
| 1 | Weekly schedule | Starts the workflow every Monday at 07:00 in the n8n time zone, once the workflow is active. It is inactive by default. |
| 2 | Run manually | Starts the workflow for a demo. |
| 3 | Load synthetic documents | Reads the project documents from this public repository. Makes up to three attempts. |
| 4 | Prepare LLM requests | Selects the eight `dev` projects, removes the reference answers and builds one request per project. The held-out `test` projects are not used. |
| 5 | Extract evidence with LLM | Asks `gpt-4o-mini` for a date or number of days, the source ID, an exact quote and a short rationale in a fixed JSON format. Makes up to three attempts. If all fail, the workflow continues. |
| 6 | Check evidence and set status | Confirms that the quote is in the cited document and contains the date or number of days. It then calculates the buffer and sets the status. No AI is used here. |
| 7 | Needs attention? | Sends `RED` and `NO_EVIDENCE` to node 8, and `AMBER` and `GREEN` to node 9. |
| 8 | Draft alert for PM | Drafts an alert with the reported status, evidence status, buffer and quote. It does not send the alert. |
| 9 | Draft status for PM | Prepares the other statuses for approval. |

## Status rules

Buffer = project deadline − expected commissioning date. The thresholds are **estimates**.

| Result | Status |
|---|---|
| Less than 30 days, including a negative buffer | `RED` |
| 30–89 days | `AMBER` |
| 90 days or more | `GREEN` |
| No date, failed evidence check or failed AI call | `NO_EVIDENCE` |

A project reported as green with a red evidence status gets a `watermelon_flag`. Every result has the approval status `PENDING_PM_APPROVAL`.

## Test results

Tested on 2026-11-30 with n8n 2.12.3, using the n8n command line.

| Test | Result |
|---|---|
| Normal run | All 8 statuses matched the documents. 5 projects went to the alert branch and 3 to the status branch. See [sample_output_synthetic.json](sample_output_synthetic.json). |
| Invalid API key | All 8 projects returned `NO_EVIDENCE` and went to the alert branch. None received a colour. |

**Example of a correct flag:** SYN-05 was reported green. The grid operator's new date leaves 10 days of buffer, so the status is red.

**Example of a false alarm:** SYN-08 is also flagged red. In this scenario, the grid operator gave a corrected date by phone, which is not in the documents. The PM should reject this flag. Recording that decision is not part of this workflow.

## Run the workflow

1. Import `workflow.json` into n8n.
2. In the environment where n8n runs, set `OPENAI_API_KEY` and `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`. Then restart n8n. n8n does not read this repository's `.env` file automatically.
3. Open the workflow and run it manually.

Allowing nodes to read environment variables gives every workflow on that n8n instance access to them. Use this setup only on a private demo instance. In production, use an n8n credential. `workflow.json` contains no API key.

`workflow.json` was exported from n8n, and instance metadata such as owner and project IDs was removed. `build_workflow.py` generates the same nodes, so n8n and the LangSmith evaluation use the same prompt and response format. The rules are written in JavaScript for n8n and in Python for the evaluation, so any change must be made in both places.

## Limits compared with production

- It reads a synthetic JSON file instead of documents from Google Drive or email.
- It returns results in n8n only. It does not write to Google Sheets, send alerts, or include an approval screen or decision log.
- It has retries and a safe result for failed AI calls, but no separate error workflow. If the documents cannot be loaded, the run stops.
- The quote check confirms that the text and date exist. It cannot prove that the AI understood the sentence correctly or chose the right date. The PM must check this.
- The date check expects English dates such as "15 July 2027". Other formats return `NO_EVIDENCE`.
- Deadlines are synthetic and do not represent a legal calculation under the EEG.
- OpenAI lists `gpt-4o-mini` as [deprecated](https://developers.openai.com/api/docs/models/gpt-4o-mini). A replacement must be selected and evaluated before a pilot.
- Real documents may contain personal data. They must not be used before the required data protection measures are in place.
