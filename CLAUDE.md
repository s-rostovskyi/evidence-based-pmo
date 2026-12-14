# Evidence-Based PMO: project guide

## Project

Evidence-Based PMO is an AI portfolio status assistant for the PMO of a solar and battery storage developer in Germany. It reads weekly project reports, grid-operator and permit correspondence, and milestone plans. It then drafts a RAG (red/amber/green) status in which every colour cites its source, and flags projects at risk of missing EEG realisation deadlines. A project manager approves each status before it reaches the CEO.

**Client (fictional):** a Berlin-based developer and EPC contractor for solar parks and battery storage. It is a medium-sized company (50–250 employees) with about 120–150 employees (estimate), 25–40 parallel projects (estimate) and English as its working language (assumption).

**Problem to solve for the CEO:** AI is seen as a black box. Every status must be traceable, reproducible and approved by a person.

**Phase:** the capstone is completed and tagged `v1.0-capstone`. The project continues as Phase 2: a pilot-ready build, non-commercial. The app moves to a real working state with public data and minimal synthetic data. There is no client, no real company data and no interviews. The fictional client profile above stays the design target. In this repository "pilot" means a pilot with a real client, as in [docs/strategic_plan.md](docs/strategic_plan.md); call the current stage "Phase 2" or "pilot-ready", never "the pilot".

The sector, use case and product name are settled. Do not reopen them unless the maintainer asks. [docs/DECISIONS.md](docs/DECISIONS.md) records all decisions and their reasons.

## Design decisions

1. **Rules live in code, not in prompts.** The LLM extracts facts from unstructured text and drafts a rationale with citations. Deterministic code calculates deadlines and sets the RAG colour.
2. **No evidence, no colour.** Each status links to the source passages behind it.
3. **A person decides.** The project manager approves or rejects each flag. Rejections are logged with a comment.
4. **Recall on red flags is the primary metric.** Precision comes second. The starting pilot targets are recall ≥ 0.9 and precision ≥ 0.6 (estimate). They are calibrated on synthetic data and must be re-checked on real public data where possible.
5. **The held-out test set is never used to tune prompts.**
6. **The system assesses projects, not people.** Scoring individual project managers is out of scope.
7. **ROI rests on measurable reporting time saved**, minus the time spent reviewing false alarms. Avoided penalties are a separate expected-loss scenario with explicit probabilities. They are never presented as guaranteed savings.
8. **The product gives earlier warning.** It does not make grid operators or authorities act faster.
9. **Compliance claims stay cautious.** The working EU AI Act classification is minimal risk plus Art. 4 (AI literacy), with documented checks against Annex III points 2 and 4. Write "prepared", not "fully compliant".

## Stack

| Area | Tools |
|---|---|
| Public data | Marktstammdatenregister (MaStR) via `open-mastr`, pandas |
| Review app and workflow | LangGraph, Streamlit, FastAPI, read-only MCP server, RAG with a reranker, Presidio |
| Monitoring and evaluation | LangSmith |
| Dashboard | Tableau (`.twbx`, `dashboard/`): capstone artefact, kept, not extended unless the maintainer asks |
| Proof of concept | n8n (`n8n/`): capstone artefact, kept, not extended unless the maintainer asks |

## Repository layout

Current tree (tracked files). [docs/STATUS.md](docs/STATUS.md) shows the state of the work.

| Path | Content |
|---|---|
| `mvp/` | Review app, workflow, rules, LLM module, retrieval, redaction, API, MCP server, evaluation, tests, demo and documentation (`mvp_documentation.md`) |
| `data/` | Public (MaStR) and synthetic data with their generator scripts, labelled by origin; `README.md` documents sources and labels |
| `docs/` | `STATUS.md`, `DECISIONS.md`, ROI and risk, EU AI Act, GDPR, strategic plan, screenshots; `history/` holds frozen records |
| `research/` | `sector_research.md`, `opportunities_risks.md`, `use_cases.md` |
| `dashboard/` | Tableau workbook, build script, data and documentation |
| `n8n/` | Proof-of-concept workflow, build script, documentation and screenshots |
| `langsmith/` | First evaluation script, datasets, results and screenshots |
| `cost_estimation/` | `cost_analysis.md`, `timeline_estimate.md` |
| `feedback/` | `round1_decision.md` |
| `use_case_definition.md` | Use case definition |
| `presentation.pdf` | Capstone presentation |
| Root files | `README.md`, `CLAUDE.md`, `requirements.txt`, `.env.example`, `.gitignore` |

**Capstone history:** `presentation.pdf`, `feedback/`, `n8n/`, `dashboard/`, `langsmith/`, `cost_estimation/` and `use_case_definition.md` are frozen capstone artefacts (course Rounds 1 and 2, IHK exam; tag `v1.0-capstone`). Do not edit them unless the maintainer asks. New work goes into `mvp/`, `data/` and `docs/`.

`docs/DECISIONS.md` is the short decision log. If a decision needs a full ADR, put it in `docs/adr/` and link it from the log. If the project needs a glossary, use `GLOSSARY.md`.

## Working rules

### Content

- Write every file in the repository in English. German legal terms may appear in brackets as reference points.
- Use only public or synthetic data. Never use real company data or real personal data from live clients. Check public datasets for personal data and remove any that is not needed.
- Label synthetic data clearly in both the file name and the documentation. Label all data as `real`, `synthetic` or `estimate`.
- Give every figure a source or mark it "estimate". State the assumptions behind each calculation.
- The repository is public. Write professional project documentation, leave out personal details and do not copy text from third-party or private material.
- State limitations openly. Results on synthetic data show that the pipeline works; only a pilot can show business value.
- Public data (for example BNetzA award lists, MaStR) is labelled `real` with its source and download date. Natural persons and other personal data not needed for the task are removed before anything is committed.
- Legal rules in code (EEG deadlines, penalties) change only with a primary source (law text or BNetzA) and its effective date, recorded in `docs/DECISIONS.md`.

### Security

- Never commit `_context/`, `_handoff/`, `_local/` or `.env`. Never force-add ignored files.
- Never print the contents of `.env` or copy keys into any file. This includes notebooks, logs, screenshots, workflow exports and traces.
- `.env.example` contains variable names with empty values only.
- Before a commit, check n8n exports for credentials, webhook URLs and account identifiers. Check screenshots for keys and personal data.

### Git

- Before every commit, show the maintainer the exact list of files and wait for explicit confirmation. Approval covers that commit only.
- Stage files by name. Do not use `git add .` or `git add -A`.
- Before every commit, run `git status` and `git check-ignore -v .env _context _handoff _local`.

### Local folders

- `_handoff/` holds files prepared outside Claude Code (prompts, drafts, `reference/`).
- `_local/` holds local data the app uses but git must not hold, for example the demo state `_local/pmo_demo_runtime` (start the app with `PMO_RUNTIME_DIR` pointing there).
- Both are git-ignored and may be missing in a fresh clone.

### Sessions

- At the start of each session, read `docs/STATUS.md` and `docs/DECISIONS.md`.
- Add each new decision to `docs/DECISIONS.md` as `date | decision | why`.
- At the end of each session, update `docs/STATUS.md`.

## Design direction (review app, `mvp/app.py`)

Style "Slate": one dark theme, cobalt accent. Chosen on 2026-12-07 (docs/DECISIONS.md, Design). Reference samples: `_handoff/reference/style_a1_cobalt.html` and its screenshot `_handoff/reference/style_a1_cobalt_1440.png` (local and git-ignored, may be missing in a fresh clone; the tokens in this file are the source of truth).

### Character
- A strict B2B tool for a PMO: calm, information-dense, closer to an analytics dashboard than to a marketing site. A tool a project manager uses every week, not a landing page.
- Mid-dark neutral grey, never near-black and never tinted green or navy. Surfaces step lighter to show elevation; 1px hairlines instead of shadows.
- Numbers, IDs and dates in the monospace font with tabular figures, so columns align.
- Charts are quiet: hairline grid, direct labels, colour only where it carries the point.
- References for feel (not to copy): Linear, Vercel dashboard, Grafana (2026 refresh).
- Signature element: the gap between the reported status and the evidence status. Every screen makes it easy to see where a project says GREEN but the evidence says RED (red left edge on the row, its own KPI tile), and every colour leads to its source quote.

### Hard rules (do NOT do)
- One theme only. No light mode and no theme switcher: `config.toml` defines a single `[theme]` with `base = "dark"` and no `[theme.light]` / `[theme.dark]` sections, so Streamlit hides the selector.
- No gradients, glows, glassmorphism or neon. No emoji in labels, headings or buttons; Material icons from Streamlit are allowed where they help.
- No hero sections, slogans or "Welcome to ..." banners inside the app.
- No lorem ipsum, "John Doe", "Acme Corp" or "Test 123". Demo data is the synthetic corpus v2 and is labelled synthetic on every page.
- One accent colour, cobalt, used only for primary buttons, links, focus, selected filter tags and the logo. RED, AMBER, GREEN and grey (NO_EVIDENCE) are reserved for statuses and never used for decoration. A rejected draft has no colour of its own: it is a dashed outline chip with a hollow ring in the status colour and the label "(rejected)".
- Colour is never the only signal: every status has a text label.
- Message boxes: `st.success`, `st.info` and `st.warning` use the neutral raised surface (`#2B2F35`) and the text colour (`config.toml`); the icon carries the meaning, and every message box has one (tested in `mvp/tests/test_app.py`). `st.error` keeps Streamlit's red, because an error must stand out. Inline code uses the text colour on the raised surface.
- Filters are `st.multiselect`, not `st.pills`: a selected pill draws its label in the accent at 3.2:1 on the page.
- No CSS that targets Streamlit's generated class names (`st-emotion-cache-*`, `data-testid` hacks). Use `config.toml` theming first, `st.html` only for our own components.
  Exception: mvp/ui.py hides Streamlit's running-man status icon by its data-testid and draws a plain spinner. If a Streamlit upgrade breaks the selector, the default icon returns; nothing else depends on it.
  Exception: mvp/static/app.css draws a 2px `#749DF4` focus ring (`outline-offset: 2px`) on `button`, `input`, `textarea`, `a` and `[role="tab"]` with `:focus-visible`, because Streamlit's own ring (the accent at 50% opacity) is below 3:1. Standard element selectors only, no Streamlit class names or data-testid; `!important` because Streamlit's rules on its own classes are more specific.
- No fonts loaded from Google's servers at runtime. Fonts are self-hosted in `mvp/static/fonts/` (GDPR, and offline mode must work).

### Tokens
| Token | Value | Use |
|---|---|---|
| Page | `#1C1E22` | `backgroundColor` |
| Panel | `#23262B` | `secondaryBackgroundColor` (sidebar, inputs), cards in our HTML |
| Raised | `#2B2F35` | hover rows, selected nav item |
| Hairline | `#353A41` | `dataframeBorderColor`, dividers in our HTML |
| Control border | `#6E7581` | `borderColor` (3:1 on page and panel) |
| Text | `#E8EAED` | `textColor` |
| Secondary text | `#A3A9B2` | captions in our HTML |
| Accent | `#2D6AEE` | `primaryColor` (white label 4.76:1) |
| Link and focus | `#749DF4` | `linkColor`, focus rings in our HTML |
| RED / AMBER / GREEN / NO_EVIDENCE | `#E5534B` / `#D99A1E` / `#4CC27F` / `#7A818C` | `COLOURS` in `mvp/views.py` |

- Status colours are tuned for the dark page and are the app's own set. The Tableau dashboard is drawn on white and keeps its own set in `dashboard/build_dashboard.py` (same order, same hue family). Do not copy one set into the other.
- Type: Inter (text) and Roboto Mono (numbers, IDs, dates), set in `config.toml` (`font`, `codeFont`, `[[theme.fontFaces]]`).
- Spacing: 4px base scale (4, 8, 12, 16, 24, 32, 48).
- Radius: `baseRadius = "6px"`; chips 4px. Prefer 1px borders over shadows.
- Logo: "Split disc" (`mvp/static/logo_*.png`, masters in `mvp/static/logo/*.svg`): a disc cut in two, the evidence half shifted against the reported half. Always on the cobalt tile (icon, favicon and the wordmark above the sidebar navigation); the bare mark is only for documents on white.
- Our own HTML (`st.html`): there is one theme, so it may use the tokens above directly. Untrusted text is still always escaped.
- Wide tables in our own HTML scroll inside a focusable region (class `pmo-scroll`, `tabindex="0"`, `role="region"`, named by the table caption) with the 2px `#749DF4` focus ring.

### Copy
- Sentence case everywhere. Buttons are verbs ("Assess portfolio", "Approve", "Download report").
- The same action keeps the same name in buttons, messages and the decision log.
- Errors say what happened and what to do next, without apologising and without technical details.
- Empty states explain what will appear and name the first action.
- Status labels are fixed codes: RED, AMBER, GREEN, NO EVIDENCE, and '(rejected)' for a rejected draft. They match the API, the decision log and Tableau. "AI-drafted, needs approval" until a person decides.

### Accessibility
- WCAG 2.1 AA on the dark theme: 4.5:1 for text (captions included, which Streamlit draws at 60% opacity), 3:1 for input borders, focus rings, chart marks and the accent against the page and the panel.
- Check contrast with `contrast()` in `mvp/views.py`; the theme test in `mvp/tests/test_app.py` covers every pair.

### Definition of done for any UI change
1. Playwright screenshots at 1920 and 1366 px of every page on the demo path. Tool: `python _handoff/reference/tools/shoot_ui.py` (local, see its docstring).
2. Check the empty, loading, error and filled states.
3. Run `/design:design-critique` and `/design:accessibility-review` on the screenshots and fix what they find.
4. Run `/design:ux-copy` on all visible text.
5. Re-take the screenshots and compare before and after.
6. All MVP tests pass.
