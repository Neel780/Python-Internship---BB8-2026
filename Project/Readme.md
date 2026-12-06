# CSV to Interactive Dashboard

## Student and Project

- **Student:** Neelkumar Bakulbhai Suthar
- **Enrollment number:** 2410040459
- **Project type:** Full-Stack Python Data Dashboard (Web Application)

---

## Purpose and Expected Result

The application lets a user upload a CSV file through a modern web interface and quickly explore its contents through summaries, interactive charts, and dynamic filters. It makes data analysis accessible without requiring the user to write code. The original uploaded CSV is treated as read-only and is never modified on disk.

---

## Architecture & Technology Stack

Instead of using a Python-only UI framework, this project separates the **frontend** and **backend** to deliver a custom, responsive, design-rich web interface powered by Python data processing.

| Layer | Technology / Library | Role |
|---|---|---|
| **Frontend Structure** | HTML5 | Semantic dashboard layout, drag-and-drop upload zone, filter controls, and modals. |
| **Frontend Styling** | CSS3 / Tailwind CSS | Custom modern UI design, responsive grid, KPI cards, dark/light theme, and smooth transitions. |
| **Frontend Logic** | JavaScript (ES6+ / Fetch API) | Handles CSV uploads, live filter updates, and asynchronous communication with the backend without full-page reloads. |
| **Data Visualization** | Plotly.js (or Chart.js) | Interactive, responsive charts (bar, line, scatter, histogram, pie) with hover tooltips, zoom, and PNG export. |
| **Backend API** | Python 3 + Flask (or FastAPI) | Serves the web app, exposes REST API endpoints for upload/filtering/charting, and returns clean JSON responses. |
| **Data Engine** | `pandas` | Reads CSV files, detects column types, handles null values, filters rows, and calculates statistical summaries. |
| **Encoding & Utilities** | `chardet` / `csv.Sniffer` / `pathlib` | Automatically detects file encodings/delimiters and supports optional local file path loading. |

---

## Null-Value Handling Policy (Smart Imputation)

To ensure accurate charts and statistics without distorting small datasets or hiding data-quality issues, the dashboard uses a **non-destructive, threshold-based null-handling strategy** (applied only to an in-memory copy of the dataset):

| Missing Values in Column | Default Strategy | Reasoning |
|---|---|---|
| **Low** (`1–3` nulls or `< 5%` of rows) | **Keep as Null** *(optional: Drop Rows)* | A few missing entries barely impact summaries or trends; keeping them preserves data integrity without introducing artificial guesses. |
| **Moderate** (`> 3` nulls or `5% – 40%` of rows) | **Auto-Impute by Data Type:**<br>• **Numeric:** Fill with **Mean** (Average) — or **Median** if strong outliers exist.<br>• **Categorical / Text:** Fill with **Mode** (most frequent value) or `"Unknown"`.<br>• **Dates:** Keep Null or apply forward-fill. | Dropping too many rows shrinks the dataset and distorts visualizations; statistical imputation keeps charts complete and reliable. |
| **High** (`> 50%` of rows) | **Keep as Null + Display Warning** | Imputing more than half a column creates misleading patterns. The column is flagged in the **Data Quality Scorecard** instead. |

### Transparency & User Control
- **Auto-Clean Notification:** Whenever automatic imputation runs, the dashboard shows a clear notice (e.g., *"Sales had 14 missing values (8.2%) → Auto-filled with Mean (1,240.50)"*).
- **Manual Override:** Users can switch any column's handling method in the **Data Cleaning Sandbox** (`Auto-Smart`, `Keep Nulls`, `Drop Rows`, `Fill Mean`, `Fill Median`, `Fill Mode`).

---

## Research

- **Basic CSV Explorers** — *GitHub (`AmirhosseinHonardoust/Data-Storytelling-Dashboard`, `DylanTapiaVargas999/Streamlit-`), DEV Community*
  - Upload CSV, preview rows, auto-detect numeric/categorical columns, show `describe()` stats (mean, min, max), generate basic histograms/scatter plots, and optionally export a copy.
  - Reference: https://github.com/AmirhosseinHonardoust/Data-Storytelling-Dashboard

- **Automated EDA Tools** — *ydata-profiling (formerly pandas-profiling) docs & Medium*
  - Generates a complete HTML report with missing-value heatmaps, duplicate counts, correlation matrices (Pearson/Spearman), skewness warnings, and distributions.
  - Reference: https://github.com/data-centric-ai-community/fg-data-profiling

- **Drag-and-Drop BI Wrappers** — *PyGWalker (Kanaries docs, GeeksforGeeks)*
  - Provides a Tableau-like drag-and-drop interface so non-coders can map columns onto X/Y axes intuitively.
  - Reference: https://docs.kanaries.net/pygwalker

- **Modern High-Speed Dashboards** — *Plotly.js Docs, DuckDB Blog, FastAPI/Flask Patterns*
  - Uses asynchronous API calls (AJAX/Fetch) to avoid full-page reloads, interactive chart click-to-drill-down events, shareable filter URLs via query parameters, and optional DuckDB/Polars integration for large CSV files.
  - Reference: https://plotly.com/javascript/

- **Project Overview**
  - Reference: https://share.gemini.google/ftApYLlRJBkJ

---

## Main Features

- **CSV Upload & Preview:** Drag-and-drop CSV upload with a quick table preview before analysis.
- **Dataset Overview:** Displays row and column counts, detected data types, column names, and missing-value counts.
- **Interactive Chart Builder:** Select columns and generate suitable charts (bar, line, scatter, histogram, pie) based on detected column types.
- **Dynamic Filters:** Filter data by categories, date ranges, or numeric sliders, updating both charts and KPIs in real time.
- **Statistical Summaries:** Displays counts, totals, averages, minimums, and maximums.
- **Plain-Language Error Handling:** Clearly explains empty files, malformed CSVs, delimiter mismatches, or unsupported encodings.

## Other Features

- **Data Quality Scorecard:** Grades dataset completeness, duplicate rows, and missing-value severity.
- **Correlation & Relationship Finder:** Highlights strong relationships between numeric columns.
- **Export Filtered Data & Charts:** Download the filtered/cleaned dataset as a new CSV or save charts as PNG images.
- **KPI Cards with Deltas:** Top-level metric cards showing filtered values compared against the full dataset.

## Add-On Features

- **Smart Chart Recommender:** Suggests the best chart type for chosen columns with a plain-English explanation (e.g., *Date + Numeric → Line Chart*).
- **Non-Destructive "What-If" Data Cleaning Sandbox:** Experiment with null-value imputation rules and preview the impact without altering the original file.
- **Plain-English "Auto-Insights" Generator:** Rule-based summaries (no paid AI API required) highlighting top categories, spikes, and outliers.
- **Dual-Mode Interface:** Toggle between *Guided Mode* (for beginners) and *Free-Explore / Query Mode* (for advanced users).
- **One-Click Executive Summary Export:** Generates a clean, printable HTML report of the current dashboard state.

---

## Technical Improvements

- **Zero Full-Page Reloads:** Uses JavaScript `fetch()` calls to update charts and KPI cards asynchronously via JSON APIs.
- **Automatic Encoding & Delimiter Detection:** Handles UTF-8, Latin-1, and custom separators (comma, semicolon, tab) automatically, with a fallback selector if detection fails.
- **Click-to-Drill-Down Charts:** Clicking a bar or data point in Plotly.js filters the underlying preview table to show matching raw rows.
- **Built-In Sample Datasets:** Includes ready-to-load sample CSVs (e.g., Retail Sales, Student Survey) for instant testing and demos.
- **Session Privacy & Size Limits:** Enforces a safe upload size limit for local demos and clears temporary session data when the session ends unless the user exports a copy.

---

## System Flows

### 1. Upload, Clean, and Explore a CSV

```mermaid
flowchart TD
    A[Open Web Dashboard] --> B[Upload CSV via Drag & Drop]
    B --> C[Python Backend Reads CSV & Detects Types/Encoding]
    C --> D{File readable?}
    D -->|No| E[Show plain-language format or encoding guidance]
    D -->|Yes| F[Run Null-Value Check & Threshold Policy]
    F --> G[Return JSON: Preview, Quality Scorecard & Null Report]
    G --> H[Choose Chart, Cleaning Overrides & Filters in UI]
    H --> I[Render Interactive Charts & KPIs]
