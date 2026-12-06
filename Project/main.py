"""
main.py — Flask Web Server & REST API Entry Point
=================================================
Think of this file as the "waiter" between the browser (HTML/JS) and the
data engine (analyzer.py).
"""

import io
import os
import uuid
from pathlib import Path
from typing import Any, Dict

from flask import Flask, Response, jsonify, render_template, request, send_file

import analyzer

# Initialize the Flask web application
app = Flask(__name__)

# Enforce a 25 MB upload safety limit so a huge file cannot freeze a local demo
app.config["MAX_CONTENT_LENGTH"] = analyzer.MAX_FILE_SIZE_BYTES

# In-memory session store:
# Each uploaded CSV gets a unique `session_id`. Because we only store data in
# Python memory (RAM), the user's original CSV on disk is NEVER modified.
SESSIONS: Dict[str, Dict[str, Any]] = {}

# Folder where built-in sample CSVs live (used for instant 1-click demos)
SAMPLE_DIR = Path(__file__).parent / "sample_data"


def get_session(session_id: str) -> Dict[str, Any]:
    """
    Look up an active user session by its ID.
    Raises a clear error if the server restarted or no file has been loaded yet.
    """
    if not session_id or session_id not in SESSIONS:
        raise KeyError("Session expired or dataset not loaded. Please upload a CSV or load a sample dataset.")
    return SESSIONS[session_id]


def build_session_payload(session_id: str) -> Dict[str, Any]:
    """
    Master builder: runs the full data pipeline on the active session and
    packages everything the dashboard needs into one JSON dictionary.

    Pipeline order:
      1. Apply 3-tier smart null cleaning (plus any manual Sandbox overrides).
      2. Extract column metadata (min, max, categories) for sidebar filters.
      3. Generate Smart Chart Recommendations, Correlations, KPIs, and Auto-Insights.
      4. Build the default initial chart and first 100 preview rows.
    """
    sess = SESSIONS[session_id]

    # Step 1: Clean a fresh copy of raw_df (non-destructive)
    cleaned_df, cleaning_log, scorecard = analyzer.apply_smart_cleaning(
        sess["raw_df"],
        sess["col_types"],
        overrides=sess["overrides"],
        drop_duplicates=sess["drop_duplicates"],
    )
    # Cache cleaned results in the session so filter requests stay fast
    sess["cleaned_df"] = cleaned_df
    sess["cleaning_log"] = cleaning_log
    sess["scorecard"] = scorecard

    # Step 2 & 3: Compute dashboard components
    columns_meta = analyzer.build_column_metadata(cleaned_df, sess["col_types"])
    recommendations = analyzer.recommend_charts(cleaned_df, sess["col_types"])
    correlations = analyzer.compute_correlations(cleaned_df, sess["col_types"])
    kpis = analyzer.compute_kpis(cleaned_df, cleaned_df, sess["col_types"])
    insights = analyzer.generate_auto_insights(
        cleaned_df, sess["col_types"], scorecard, cleaning_log, correlations
    )
    preview = analyzer.format_preview_rows(cleaned_df, limit=100)

    # Step 4: Automatically build the #1 recommended chart so the screen isn't blank
    default_chart = None
    if recommendations:
        r0 = recommendations[0]
        default_chart = analyzer.build_chart_payload(
            cleaned_df, sess["col_types"], r0["chart_type"], r0["x"], r0["y"], agg=r0["agg"]
        )

    return {
        "session_id": session_id,
        "filename": sess["filename"],
        "file_meta": sess["file_meta"],
        "columns": columns_meta,
        "cleaning_log": cleaning_log,
        "scorecard": scorecard,
        "drop_duplicates": sess["drop_duplicates"],
        "recommendations": recommendations,
        "correlations": correlations,
        "kpis": kpis,
        "insights": insights,
        "preview": preview,
        "default_chart": default_chart,
    }


# ------------------------------------------------------------------------------
# PAGE ROUTE
# ------------------------------------------------------------------------------
@app.route("/")
def home():
    """Serve the main single-page dashboard HTML."""
    return render_template("index.html")


# ------------------------------------------------------------------------------
# API ROUTES (Called asynchronously by JavaScript via fetch())
# ------------------------------------------------------------------------------
@app.route("/api/samples", methods=["GET"])
def list_samples():
    """Return a list of all .csv files inside the `sample_data/` folder."""
    samples = []
    if SAMPLE_DIR.exists():
        for p in sorted(SAMPLE_DIR.glob("*.csv")):
            samples.append(
                {
                    "id": p.name,
                    "label": p.stem.replace("_", " ").title(),
                    "size_kb": round(p.stat().st_size / 1024, 1),
                }
            )
    return jsonify({"samples": samples})


@app.route("/api/upload", methods=["POST"])
def upload_csv():
    """
    Receive an uploaded CSV file, validate it, detect encoding/delimiter,
    store it in a new in-memory session, and return the full dashboard payload.
    """
    if "file" not in request.files:
        return jsonify({"error": "No file was uploaded. Please choose a CSV file."}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "No file selected."}), 400

    # Only allow standard delimited text formats
    if not file.filename.lower().endswith((".csv", ".txt", ".tsv")):
        return jsonify({"error": "Unsupported file type. Please upload a .csv (or delimited .txt/.tsv) file."}), 400

    # Optional manual overrides from the upload screen's dropdowns
    encoding = request.form.get("encoding", "auto")
    delimiter = request.form.get("delimiter", "auto")

    try:
        raw_bytes = file.read()
        raw_df, file_meta = analyzer.read_csv_safely(raw_bytes, encoding, delimiter)
        col_types = analyzer.classify_columns(raw_df)
    except ValueError as e:
        # Return plain-language error message to display in the UI
        return jsonify({"error": str(e)}), 400

    session_id = str(uuid.uuid4())

    # Memory safety: keep at most 10 active sessions in RAM by removing the oldest
    if len(SESSIONS) >= 10:
        oldest_key = next(iter(SESSIONS))
        del SESSIONS[oldest_key]

    SESSIONS[session_id] = {
        "filename": file.filename,
        "raw_bytes": raw_bytes,
        "raw_df": raw_df,
        "file_meta": file_meta,
        "col_types": col_types,
        "overrides": {},
        "drop_duplicates": False,
    }
    return jsonify(build_session_payload(session_id))


@app.route("/api/load-sample/<sample_name>", methods=["POST"])
def load_sample(sample_name: str):
    """Load one of the built-in sample CSVs from `sample_data/`."""
    # Path(...).name prevents directory traversal attacks (e.g., ../../secret)
    safe_name = Path(sample_name).name
    sample_path = SAMPLE_DIR / safe_name
    if not sample_path.exists():
        return jsonify({"error": f"Sample dataset '{safe_name}' not found."}), 404

    raw_bytes = sample_path.read_bytes()
    raw_df, file_meta = analyzer.read_csv_safely(raw_bytes)
    col_types = analyzer.classify_columns(raw_df)

    session_id = str(uuid.uuid4())
    SESSIONS[session_id] = {
        "filename": safe_name,
        "raw_bytes": raw_bytes,
        "raw_df": raw_df,
        "file_meta": file_meta,
        "col_types": col_types,
        "overrides": {},
        "drop_duplicates": False,
    }
    return jsonify(build_session_payload(session_id))


@app.route("/api/clean", methods=["POST"])
def update_cleaning():
    """
    Called when the user changes a column's null strategy or toggles
    'Drop exact duplicate rows' in the Data Cleaning Sandbox.
    Re-runs cleaning on raw_df (non-destructive) and returns updated stats.
    """
    data = request.get_json(silent=True) or {}
    try:
        sess = get_session(data.get("session_id"))
    except KeyError as e:
        return jsonify({"error": str(e)}), 404

    sess["overrides"] = data.get("overrides", sess["overrides"])
    sess["drop_duplicates"] = bool(data.get("drop_duplicates", sess["drop_duplicates"]))
    return jsonify(build_session_payload(data["session_id"]))


@app.route("/api/analyze", methods=["POST"])
def analyze_filtered():
    """
    Live dashboard update endpoint.
    Called whenever the user changes a sidebar filter, clicks a chart bar
    (drill-down), runs a pandas query, or changes chart axes/aggregation.
    """
    data = request.get_json(silent=True) or {}
    try:
        sess = get_session(data.get("session_id"))
    except KeyError as e:
        return jsonify({"error": str(e)}), 404

    cleaned_df = sess["cleaned_df"]
    col_types = sess["col_types"]

    # Apply all active filters (categories, ranges, dates, drill-down, query)
    filtered_df, query_error = analyzer.apply_filters(
        cleaned_df,
        col_types,
        filters=data.get("filters"),
        query_expr=data.get("query_expr"),
        drilldown=data.get("drilldown"),
    )

    # Rebuild the requested Plotly chart using the filtered rows
    chart_cfg = data.get("chart") or {}
    chart = analyzer.build_chart_payload(
        filtered_df,
        col_types,
        chart_type=chart_cfg.get("chart_type", "bar"),
        x_col=chart_cfg.get("x"),
        y_col=chart_cfg.get("y"),
        color_col=chart_cfg.get("color"),
        agg=chart_cfg.get("agg", "sum"),
    )

    # Recalculate KPIs (comparing filtered vs full), correlations, insights & table
    metric_col = data.get("metric_col") or chart_cfg.get("y")
    kpis = analyzer.compute_kpis(cleaned_df, filtered_df, col_types, metric_col=metric_col)
    correlations = analyzer.compute_correlations(filtered_df, col_types)
    insights = analyzer.generate_auto_insights(
        filtered_df, col_types, sess["scorecard"], sess["cleaning_log"], correlations
    )
    preview = analyzer.format_preview_rows(filtered_df, limit=100)

    return jsonify(
        {
            "chart": chart,
            "kpis": kpis,
            "correlations": correlations,
            "insights": insights,
            "preview": preview,
            "filtered_rows": len(filtered_df),
            "query_error": query_error,
        }
    )


@app.route("/api/export/csv", methods=["POST"])
def export_csv():
    """Export the currently filtered & cleaned dataset as a downloadable CSV."""
    data = request.get_json(silent=True) or {}
    try:
        sess = get_session(data.get("session_id"))
    except KeyError as e:
        return jsonify({"error": str(e)}), 404

    filtered_df, _ = analyzer.apply_filters(
        sess["cleaned_df"],
        sess["col_types"],
        filters=data.get("filters"),
        query_expr=data.get("query_expr"),
        drilldown=data.get("drilldown"),
    )
    # Write CSV into an in-memory buffer so we don't leave temp files on disk
    buf = io.BytesIO()
    filtered_df.to_csv(buf, index=False)
    buf.seek(0)
    out_name = f"cleaned_{Path(sess['filename']).stem}.csv"
    return send_file(buf, mimetype="text/csv", as_attachment=True, download_name=out_name)


@app.route("/api/export/report", methods=["POST"])
def export_report():
    """Generate and download a standalone, print-ready Executive HTML Report."""
    data = request.get_json(silent=True) or {}
    try:
        sess = get_session(data.get("session_id"))
    except KeyError as e:
        return jsonify({"error": str(e)}), 404

    filtered_df, _ = analyzer.apply_filters(
        sess["cleaned_df"],
        sess["col_types"],
        filters=data.get("filters"),
        query_expr=data.get("query_expr"),
        drilldown=data.get("drilldown"),
    )
    kpis = analyzer.compute_kpis(sess["cleaned_df"], filtered_df, sess["col_types"])
    correlations = analyzer.compute_correlations(filtered_df, sess["col_types"])
    insights = analyzer.generate_auto_insights(
        filtered_df, sess["col_types"], sess["scorecard"], sess["cleaning_log"], correlations
    )
    preview = analyzer.format_preview_rows(filtered_df, limit=15)

    html = analyzer.generate_executive_html_report(
        sess["filename"], kpis, sess["scorecard"], sess["cleaning_log"], insights, preview
    )
    out_name = f"executive_report_{Path(sess['filename']).stem}.html"
    return Response(
        html,
        mimetype="text/html",
        headers={"Content-Disposition": f'attachment; filename="{out_name}"'},
    )


if __name__ == "__main__":
    # Start local development server on http://127.0.0.1:5000
    app.run(debug=True, host="127.0.0.1", port=5000)
