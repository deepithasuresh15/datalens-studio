# DataLens Studio

**Private business intelligence + grounded analytics copilot.** A Python-first portfolio prototype that combines interactive BI dashboards, local Excel/CSV analysis and retrieval-grounded natural-language queries. The demo works offline with no API key or paid dependency.

![DataLens dashboard with fictional sales data](docs/dashboard.png)

## Features
- Six KPI cards (revenue, gross profit, orders, units, margin and average order value), comparison periods, interactive region/category/date filters, line, bar, donut, heatmap and stacked charts.
- Browse 960 synthetic orders; inspect data quality, drill into slices and download filtered CSV reports.
- Upload a spreadsheet, choose its sheet and analysis objective, inspect inferred column types, select a metric/category/date and generate appropriate charts and arithmetic insights from actual values.
- Ask factual questions against the fictional sales database. Retrieve business glossary definitions, compile a structured plan into parameterized read-only SQL, inspect query results, citation and caveats.
- Optional OpenAI-compatible LLM planner and dense-embedding retrieval; offline mode uses TF-IDF and deterministic rules, not a live generative model.

![Workbook analysis with a synthetic sample Excel sheet](docs/workbook.png)

## Architecture

```mermaid
flowchart TD
  UI[Browser dashboard] --> API[Python HTTP server]
  API --> BI[BI metrics and filters]
  API --> WB[Bounded XLSX and CSV parser]
  WB --> CALC[Local aggregation and charts]
  API --> RET[Glossary retrieval]
  RET --> PLAN[Rule planner or optional LLM]
  PLAN --> VALID[Allowlisted plan validation]
  VALID --> SQL[Parameterized SELECT compiler]
  BI --> DB[(Synthetic SQLite)]
  SQL --> DB
  DB --> UI
  CALC --> UI
```

**Stack:** Python 3.9+, SQLite, standard-library HTTP/JSON/ZIP/XML, HTML/CSS/JavaScript; optional compatible chat and embedding endpoints. No web framework or npm package is required for offline runtime. Native SVG/CSS charts are BI-inspired, not proprietary Tableau or Power BI files.

## Run locally

```sh
git clone https://github.com/deepithasuresh15/datalens-studio.git
cd datalens-studio
python app.py
```

Open **http://127.0.0.1:8000** in a browser; Ctrl+C stops the server. On Windows, open the folder in VS Code and run the **Open DataLens in Chrome** task or double-click `Open DataLens in Chrome.cmd` (installed Chrome; fallback port 8001 when an older server occupies 8000). See [Windows guide](README-WINDOWS.md).

### Try the demo
1. Select Q4 and Bengaluru; click a category chart to drill down.
2. In Analytics Copilot, ask “Which region had the most net revenue last quarter?” Inspect the retrieved definition, structured plan, SQL and results. The simulated reference date is 15 Jan 2026; dataset covers 2025.
3. Upload [sample workbook](tests/fixtures/sample-workbook.xlsx), select Retail Sales and request profit by region/month. Configure subtraction Revenue minus Cost, choose charts and export.
4. Ask an unsupported metric such as EBITDA to see a refusal.

## Model configuration

Offline is the tested default. For experimental real model integrations, copy `.env.example` to an untracked `.env`. Configure compatible `LLM_BASE_URL`, `LLM_MODEL` and optional `EMBEDDING_BASE_URL`, `EMBEDDING_MODEL` (and API keys when required). Remote HTTPS or loopback HTTP only. Provider interfaces are tested with mocked responses; **no live model has been configured or benchmarked**. Calls may incur costs. Workbook schema recommendations require explicit consent and send purpose plus column names/types, never cell values. The synthetic sales copilot sends questions and glossary definitions, not rows. Do not enter confidential information into external model modes.

## Tests and evaluation

```sh
python -m unittest discover -s tests -v
python evaluate.py
node tests/chrome_smoke.cjs
```

45 Python tests; real isolated Chrome desktop/mobile integration (Node.js 24 and installed Chrome) exercises dashboard, upload, charts, CSV, filtering and refusals. Evaluation uses six fixed offline queries and three unsafe requests, not a real model accuracy benchmark. See [evaluation matrix](EVALUATION.md).

## Security and limitations
- Only allowlisted plans compile to parameterized SELECT SQL; SQLite query-only mode and authorizer block mutation.
- Local-only server, bounded workbook parsing; XLSX/CSV only, no macro execution or formula recalculation. Limits: 8 MB, 12 sheets, 5,000 rows/sheet, 60 columns and 250,000 cells. Uploads stay in temporary memory, expire after one hour or restart.
- Arithmetic observations describe associations, not causality. Verify headers, types and figures; unsupported freeform SQL, production authentication, live data connectors, forecasting and persistent production database are out of scope.
- Sample datasets/screenshots are fictional. Do not expose the local server publicly or commit actual workbooks or credentials.

## Learn the code
Read [Learning guide](LEARN.md) for exercises and the pipeline. Main files: `engine.py` (retrieval/plan/SQL), `embeddings.py` (semantic adapter), `bi.py` (BI), `workbooks.py` (generic spreadsheet analytics), `app.py` (API), `dashboard.js` / `upload.js` (UI).

**Development note:** Portfolio project designed by Deepitha Suresh with AI-assisted implementation and testing. The learning exercises and documented constraints make the implementation explainable and reproducible.
