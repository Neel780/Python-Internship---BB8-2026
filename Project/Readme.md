# CSV to Interactive Dashboard

## Student and project

- **Student:** Neelkumar Bakulbhai Suthar
- **Enrollment number:** 2410040459
- **Project type:** Python data dashboard

## Research
- Basic CSV Explorers	GitHub (amori27/data-storytelling-dashboard, DylanTapiaVargas999/Streamlit-), DEV Community
- Upload CSV, preview rows, auto-detect numeric/categorical columns, show describe() stats (mean, min, max),
- generate basic histograms/scatter plots, and optionally export a copy.
- https://github.com/AmirhosseinHonardoust/Data-Storytelling-Dashboard

- Automated EDA Tools	ydata-profiling (formerly pandas-profiling) docs & Medium
- Generates a complete HTML report in one line of code: missing-value heatmaps, duplicate counts,
- correlation matrices (Pearson/Spearman), skewness warnings, and distributions.
- https://github.com/data-centric-ai-community/fg-data-profiling

- Drag-and-Drop BI Wrappers	PyGWalker (Kanaries docs, GeeksforGeeks, Streamlit Community)
- Embeds a Tableau-like drag-and-drop interface directly inside Streamlit so
- non-coders can drag columns onto X/Y axes without dropdown menus.
- https://docs.kanaries.net/pygwalker

- Modern High-Speed Dashboards	Official Streamlit Docs, DuckDB Blog, Fastero
- Uses @st.fragment for partial reruns, on_select="rerun" for clicking/lassoing chart points to drill down into raw rows,
- bind="query-params" for shareable filter URLs, and DuckDB/Polars to query large CSVs directly without slowing down pandas.
- https://docs.streamlit.io/develop/api-reference/charts/st.plotly_chart

- Project overview using gemini
- https://docs.streamlit.io/develop/api-reference/charts/st.plotly_chart

## Technical Improvements
- Prevent full-page reloads with @st.fragment and @st.cache_data
- Automatic encoding & delimiter detection
- Click-to-drill-down charts
- Built-in sample datasets
- Memory safety with Polars or DuckDB

## Purpose and expected result

The application lets a user upload a CSV file and quickly explore its contents through summaries, charts, and filters. It should make the data easier to understand without requiring the user to write code. The original CSV is read only and is not changed.

## Main features

- Upload a CSV and show a small preview before analysis.
- Display the number of rows and columns, column names, and missing-value counts.
- Let the user select columns and choose a suitable chart.
- Add filters for categories, dates, or numeric ranges.
- Show basic summaries such as counts, totals, averages, minimums, and maximums.
- Report file or data problems in plain language.

## Other features 
- Data Quality Scorecard
- Correlation & Relationship Finder
- Export Filtered Data & Charts
- KPI Cards with Deltas

## Add-on features
- "Smart Chart Recommender" with Plain-English Reasoning
- Non-Destructive "What-If" Data Cleaning Sandbox
- Plain-English "Auto-Insights" Narrative Generator (No Paid API Needed)
- Dual-Mode Interface: "Guided Mode" vs. "SQL / Free-Explore Mode"
- One-Click "Executive Summary" HTML Report Export
