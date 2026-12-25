# DataLens v4 Studio - Windows / VS Code

The entire interface uses the same charcoal and pastel-blue design tokens as BuildTrack Studio. Charts, input controls, tables, upload workflows and responsive mobile layout follow the dark theme; analytics are unchanged. Refresh the current browser page to load the updated assets. No server restart is required.

### Open the upgraded dashboard in Google Chrome

Double-click **Open DataLens in Chrome.cmd** in this project folder. Alternatively, in VS Code run Tasks: Run Task > Open DataLens in Chrome. This opens the actual installed Chrome directly, not the default URL handler. If an older server occupies 8000, the v4 launcher tries 8001 without stopping it. If Chrome shows an older dashboard, close your old DataLens terminal with Ctrl+C, then relaunch and refresh. Keep the launcher terminal open while using the app.

### New premium BI functionality

- Six KPI cards: revenue, gross profit, completed orders, units, gross margin and AOV. Choose Q4 to see prior equal-length period changes; unavailable comparison windows are honestly labeled.
- Monthly revenue and profit line chart with metric switching, category donut chart, region ranked bar chart, gross-margin bars, region/category heatmap with click-to-filter, revenue/cost breakdown and order-status stacked bar.
- Custom dates, quarter presets, geography and product filters. Click category legend/region bars/matrix to drill into a slice; reset restores full year.
- Calculated insight brief, dataset health, and 960-row synthetic order explorer (status, pagination and filtered CSV exports). Export dashboard summary and individual AI results too.
- New backend bi.py uses the original query-only synthetic SQLite dataset. Frontend dashboard.js and style.css are local, no paid visualization services or remote dependencies.

Validation: python -m unittest discover -s tests -v (45 tests), node tests/chrome_smoke.cjs (isolated Chrome integration with a temporary profile; no personal browser touched).

DataLens is a local portfolio demo. It is a business intelligence dashboard with an analytics copilot. The data is simulated retail orders for 2025; do not treat it as a real company report.

## Quick start (no install or account required)

1. Open this project folder in VS Code.
2. Open Terminal > New Terminal.
3. Run `python app.py`
4. Open http://127.0.0.1:8000 in your browser.
5. Explore the dropdowns for period, geography and product category. Then ask one of the example business questions.
6. Stop the server with Ctrl+C in that terminal. If an existing DataLens server is running, simply open the browser URL instead.
7. Run `python -m unittest discover -s tests -v` to check the automated tests.

Python 3.9 on Windows was tested. No pip dependencies for this project. No API key is required for the default mode.

## Upload your own workbook (Excel / CSV)
1. Open DataLens in Chrome, then go to **Upload & Analyse** immediately above the demo dashboard.
2. Choose an Excel .xlsx or CSV file and click Load workbook. Pick the sheet. The first nonblank row acts as the header; preview detected column types and source row numbers. Empty cells, duplicate rows and formula counts are visible.
3. Describe the analysis you need: for example, "Analyse profit and losses by region and month." Choose a numeric metric, category, date, optional subtraction column (Revenue minus Cost), aggregation (sum, mean or count), category/date filters, and charts. Leave Auto selected for recommendations.
4. Click Generate dashboard. View actual calculated KPIs, a ranked category bar chart, positive-only contribution pie/donut, time trend and distribution histogram depending on the available columns and selections. Read highest/lowest source rows, grouping, observed period changes and category arithmetic contributions. These explanations describe the data, not proven causes. Use Export analysis CSV to save the results.
5. Click Clear workbook to discard the in-memory session. The workbook is not uploaded to any remote service; data sessions automatically expire after one hour or server restart, with at most three active uploads. Local analysis has a limit of 8 MB, 12 sheets, 5,000 data rows per sheet, 60 columns and 250,000 cells across the workbook. .xlsx and CSV only; .xls and macro-enabled files are unsupported. Formula cells are never executed: only cached values are read and missing cached formulas are counted. Dates support ISO and common Indian date formats or Excel date styling. Check header/type inference and numbers before drawing conclusions.
6. Optional model planning: configure the existing LLM endpoint first. A separate unchecked consent box explicitly authorizes sending just the user-entered purpose and column names/types to that configured model to recommend schema fields. No cell values, rows or worksheet file are sent; calculations and charts always run locally. Manual field choices override the model. This optional provider integration is tested with fixtures only; no live model configured.

Try the included **tests/fixtures/sample-workbook.xlsx** (two simulated sheets: Retail Sales and Inventory). The Retail Sales sheet is deliberately small and includes negative profit. This is separate from the 960-row synthetic demo dashboard.

## What happens when I ask a question?

Example: Which region had the most net revenue last quarter?

1. Input validation rejects unsafe requests and unsupported data.
2. Retrieval chooses relevant business glossary definitions and ranks them by similarity.
3. The planner creates a constrained JSON object: metric, dimension, period, filters, sort and limit. In offline mode it uses rules; in LLM mode a configured model creates the object.
4. The application validates each field; the model never writes executable SQL.
5. A compiler creates a read-only, parameterized SQLite SELECT query.
6. SQLite computes the numbers from the synthetic dataset.
7. The app creates a grounded explanation from actual returned rows, charts, table, citation, retrieved evidence and query plan. Export the query results to CSV.

The BI dashboard separately uses the exact same metric definitions and SQL compiler for its KPIs and charts.

## Three AI modes

- Offline: TF-IDF sparse bag-of-words vectors and cosine similarity plus a rules planner. Runs entirely locally, no generative model. This is the fully tested default.
- LLM + keyword retrieval: a real configured OpenAI-compatible chat model can generate only the structured plan. Retrieved definitions are supplied as grounding context.
- LLM + semantic RAG: a real configured embedding model transforms the question and glossary documents into dense vectors. Cosine similarity searches this small in-memory vector index. The top retrieved definitions are inserted into the LLM prompt, the generated plan is validated, and database results are cited. The integration is implemented and tested with mocked provider responses; live model calls are not yet verified.

## Optional model configuration - after choosing a provider

Copy .env.example to .env. Set LLM_BASE_URL, LLM_MODEL, EMBEDDING_MODEL and EMBEDDING_BASE_URL as necessary for your provider. Provide secrets only in the local .env file; never commit them. The UI shows whether the required settings exist, not whether a connection works. An account and running local or cloud endpoint are required for real model mode. No provider or model was installed automatically. Local endpoint HTTP must be loopback; remote endpoints must use HTTPS. An external model receives only your question and synthetic metric definitions; it never receives the database rows. Avoid entering confidential data into this demo. Provider calls may cost money, so configure a free/local service or approved account only after checking terms. The offline mode remains functional regardless.

## Learning path

Start with app.py (HTTP server), then engine.py (Plan, validation, SQL and synthetic database), then embeddings.py (dense vector retrieval and cosine similarity). Read metrics.md to see why RAG uses definitions instead of guessing. Read tests/test_engine.py and tests/test_embeddings.py to see how inputs, expected results and model output are tested.

Explain in an interview why the LLM only generates a plan, not raw SQL, and SQLite is the source of numerical truth. Demonstrate the dashboard filters and a safe query; show the retrieval citation and SQL parameters. Test an injection like revenue; DROP TABLE orders and show the rejection. For live RAG, first configure the real model and verify end-to-end yourself. Workbook upload is separate from the fixed synthetic sales copilot. This prototype does not have unrestricted file ingestion, authentication, forecasting, unrestricted SQL, or a persistent production database. No claim of live model performance until actual testing.

## Evaluation

Run `python evaluate.py` for the six-question offline test suite; plan, citation and rows are checked, plus three unsafe questions. Once a real model is configured and approved, `python evaluate.py --mode rag` explicitly invokes the provider. Do not claim model accuracy until tested.

## Backup

Original ZIP retained alongside this folder; local Git history tracks code and documentation. Use the repository source and release history for reproducibility. Never commit .env.

