# Learn DataLens

1. Start app.py. Examine the local HTTP routes, JSON requests and response validation.
2. Read metrics.md and engine.py. Trace a question through TF-IDF and cosine similarity, retrieval, deterministic rule planner, allowlisted plan and parameterized SQLite SELECT. Explain why a model cannot emit executable SQL.
3. Read embeddings.py: dense vectors differ from bag-of-words TF-IDF; optional model contracts are configurable but only mocked endpoints were tested. Learn how the optional LLM receives relevant definitions and proposes the structured plan.
4. Open bi.py. Compare dashboard KPIs to individual SQL aggregations; try changing a date filter. Define gross margin versus gross profit.
5. Explore workbooks.py. Inspect the fictional sample workbook; select a sheet, inspect data types and calculate arithmetic category contribution. Why does a negative value or correlation not prove a causal explanation?
6. Run the unit tests and evaluate.py. Add a new deterministic question with an independently verified expected SQL result. Try an unsupported metric and check the refusal.
7. Interview demonstration: dashboard drilldown, cited copilot answer with validated SQL, workbook ingestion and chart, then explicit limitations. Offline retrieval is not a live LLM. Data generation is synthetic, and no external model performance is claimed.

See README.md for the architecture and privacy boundaries.