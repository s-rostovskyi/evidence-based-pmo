# Evidence-Based PMO: project guide

## Project

Evidence-Based PMO is an AI portfolio status assistant for the PMO of a solar and battery storage developer in Germany. It reads weekly project reports, grid-operator and permit correspondence, and milestone plans. It then drafts a RAG (red/amber/green) status in which every colour cites its source, and flags projects at risk of missing EEG realisation deadlines. A project manager approves each status before it reaches the CEO.

**Client (fictional):** a Berlin-based developer and EPC contractor for solar parks and battery storage. It is a medium-sized company (50–250 employees) with about 120–150 employees (estimate), 25–40 parallel projects (estimate) and English as its working language (assumption).

**Problem to solve for the CEO:** AI is seen as a black box. Every status must be traceable, reproducible and approved by a person.

The sector, use case and product name are settled. Do not reopen them unless the maintainer asks. [docs/DECISIONS.md](docs/DECISIONS.md) records all decisions and their reasons.

## Design decisions

1. **Rules live in code, not in prompts.** The LLM extracts facts from unstructured text and drafts a rationale with citations. Deterministic code calculates deadlines and sets the RAG colour.
2. **No evidence, no colour.** Each status links to the source passages behind it.
3. **A person decides.** The project manager approves or rejects each flag. Rejections are logged with a comment.
4. **Recall on red flags is the primary metric.** Precision comes second. The starting pilot targets are recall ≥ 0.9 and precision ≥ 0.6 (estimate, to be calibrated on synthetic data).
5. **The held-out test set is never used to tune prompts.**
6. **The system assesses projects, not people.** Scoring individual project managers is out of scope.
7. **ROI rests on measurable reporting time saved**, minus the time spent reviewing false alarms. Avoided penalties are a separate expected-loss scenario with explicit probabilities. They are never presented as guaranteed savings.
8. **The product gives earlier warning.** It does not make grid operators or authorities act faster.
9. **Compliance claims stay cautious.** The working EU AI Act classification is minimal risk plus Art. 4 (AI literacy), with documented checks against Annex III points 2 and 4. Write "prepared", not "fully compliant".

## Stack

| Area | Tools |
|---|---|
| Public data | Marktstammdatenregister (MaStR) via `open-mastr`, pandas |
| Dashboard | Tableau (`.twbx`), 5–7 metrics for the CEO |
| Proof of concept | n8n |
| Monitoring and evaluation | LangSmith |
| MVP (Round 2) | LangGraph, Streamlit, RAG with a reranker, Presidio |

## Repository layout

Round 1 target structure. [docs/STATUS.md](docs/STATUS.md) shows what exists so far.

| Path | Content |
|---|---|
| `data/` | Public and synthetic data, labelled by origin |
| `research/` | `sector_research.md`, `opportunities_risks.md`, `use_cases.md` |
| `dashboard/` | Tableau workbook, `dashboard_documentation.md` |
| `n8n/` | `workflow.json`, `workflow_documentation.md` |
| `langsmith/` | Test dataset and trace screenshots |
| `cost_estimation/` | `cost_analysis.md`, `timeline_estimate.md` |
| `feedback/` | `round1_decision.md`, written after the Round 1 review |
| `docs/` | `STATUS.md`, `DECISIONS.md` |
| Root | `README.md`, `requirements.txt`, `.env.example` |

`docs/DECISIONS.md` is the short decision log. If a decision needs a full ADR, put it in `docs/adr/` and link it from the log. If the project needs a glossary, use `GLOSSARY.md`.

## Working rules

### Content

- Write every file in the repository in English. German legal terms may appear in brackets as reference points.
- Use only public or synthetic data. Never use real company data or real personal data from live clients. Check public datasets for personal data and remove any that is not needed.
- Label synthetic data clearly in both the file name and the documentation. Label all data as `real`, `synthetic` or `estimate`.
- Give every figure a source or mark it "estimate". State the assumptions behind each calculation.
- The repository is public. Write professional project documentation, leave out personal details and do not copy text from third-party or private material.
- State limitations openly. Results on synthetic data show that the pipeline works; only a pilot can show business value.

### Security

- Never commit `_context/` or `.env`. Never force-add ignored files.
- Never print the contents of `.env` or copy keys into any file. This includes notebooks, logs, screenshots, workflow exports and traces.
- `.env.example` contains variable names with empty values only.
- Before a commit, check n8n exports for credentials, webhook URLs and account identifiers. Check screenshots for keys and personal data.

### Git

- Before every commit, show the maintainer the exact list of files and wait for explicit confirmation. Approval covers that commit only.
- Stage files by name. Do not use `git add .` or `git add -A`.
- Before every commit, run `git status` and `git check-ignore -v .env _context`.

### Sessions

- At the start of each session, read `docs/STATUS.md` and `docs/DECISIONS.md`.
- Add each new decision to `docs/DECISIONS.md` as `date | decision | why`.
- At the end of each session, update `docs/STATUS.md`.

## Design direction (review app, `mvp/app.py`)

### Character
- A strict B2B tool for a PMO: calm palette, closer to an analytics dashboard than to a marketing site.
- Information-dense: tables, metrics, statuses. A tool a project manager uses every week, not a landing page.
- Numbers, IDs and dates in the monospace font with tabular figures, so columns align.
- Charts are quiet: hairline grid, direct labels instead of legends, colour only where it carries the point.
- References for feel (not to copy): Linear, Stripe Dashboard, Attio.
- Signature element: the gap between the reported status and the evidence status. Every screen makes it easy to see where a project says GREEN but the evidence says RED, and every colour leads to its source quote.

### Hard rules (do NOT do)
- No purple or blue gradients, glows, glassmorphism or neon accents.
- No emoji in labels, headings or buttons. Material icons from Streamlit are allowed where they help.
- No hero sections, slogans or "Welcome to ..." banners inside the app.
- No lorem ipsum, "John Doe", "Acme Corp" or "Test 123". Demo data is the synthetic corpus v2 and is labelled synthetic on every page.
- No more than one accent colour. RED, AMBER, GREEN, grey (NO_EVIDENCE) and blue (rejected draft) are reserved for statuses and never used for decoration.
- Colour is never the only signal: every status has a text label.
- No CSS that targets Streamlit's generated class names (`st-emotion-cache-*`, `data-testid` hacks). They change between versions. Use `config.toml` theming first, `st.html` only for our own components.
  Exception: mvp/ui.py hides Streamlit's running-man status icon by its data-testid and draws a plain spinner. If a Streamlit upgrade breaks the selector, the default icon returns; nothing else depends on it.
- No fonts loaded from Google's servers at runtime. Fonts are self-hosted in `mvp/static/fonts/` (GDPR, and offline mode must work).

### Tokens
- Theme: the chosen option in `_handoff/design/theme_options.md`, copied into `mvp/.streamlit/config.toml` with `[theme.light]` and `[theme.dark]`. Both modes must work, because users switch in the app menu.
- Accent: `primaryColor` only. Streamlit draws primary button labels in white, so the accent needs 4.5:1 against white and 3:1 against the background in both modes. Links use `linkColor`.
- Status colours: the constants in `mvp/views.py` (`COLOURS`, `REJECTED`). Keep them in sync with `dashboard/build_dashboard.py`.
- Type: one text family and one monospace family, set in `config.toml` (`font`, `codeFont`, `[[theme.fontFaces]]`).
- Spacing: 4px base scale (4, 8, 12, 16, 24, 32, 48).
- Radius: `baseRadius` in `config.toml`, the same value in our own HTML components. Prefer 1px borders over shadows.
- Our own HTML (`st.html`): it cannot read the active theme reliably (`st.context.theme.type` can be wrong on first load and while switching). So text inherits the theme colour, borders use `color-mix(in srgb, currentColor 18%, transparent)`, chips set both their background and their text colour, and every pair is checked in both modes.

### Copy
- Sentence case everywhere. Buttons are verbs ("Assess portfolio", "Approve", "Download report").
- The same action keeps the same name in buttons, messages and the decision log.
- Errors say what happened and what to do next, without apologising and without technical details.
- Empty states explain what will appear and name the first action.
- Status labels are fixed codes: RED, AMBER, GREEN, NO EVIDENCE, and '(rejected)' for a rejected draft. They match the API, the decision log and Tableau. "AI-drafted, needs approval" until a person decides.

### Accessibility
- WCAG 2.1 AA in light and dark mode: 4.5:1 for text, 3:1 for input borders, focus rings and chart marks.
- Check contrast with `contrast()` in `mvp/views.py`; the theme test in `mvp/tests/test_app.py` covers both modes.

### Definition of done for any UI change
1. Playwright screenshots at 1920 and 1366 px, in light and dark mode (emulate `color_scheme`), of every page on the demo path.
2. Check the empty, loading, error and filled states.
3. Run `/design:design-critique` and `/design:accessibility-review` on the screenshots and fix what they find.
4. Run `/design:ux-copy` on all visible text.
5. Re-take the screenshots and compare before and after.
6. All MVP tests pass.
