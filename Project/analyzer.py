"""
analyzer.py — Core Data Processing & Analytics Engine (Pandas + NumPy)
======================================================================
This file contains all the "brains" of the dashboard. It has ZERO web/HTML
code — it only takes raw CSV bytes or pandas DataFrames and returns clean
Python dictionaries ready to be converted into JSON by `main.py`.
"""

import csv
import io
import math
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

# Make chardet optional so the app still runs even if chardet isn't installed
try:
    import chardet
except ImportError:
    chardet = None
import numpy as np
import pandas as pd


# 25 MB upload limit to keep local demos fast and prevent RAM exhaustion
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024


def safe_float(val: Any) -> Optional[float]:
    """
    Convert a numpy/pandas number into a plain Python float rounded to 4 decimals.
    Why? Standard JSON cannot serialize `NaN` or `Infinity` — this turns them into `None`.
    """
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return round(f, 4)
    except (ValueError, TypeError):
        return None


# ==============================================================================
# SECTION 1: SAFE CSV READING (ENCODING & DELIMITER DETECTION)
# ==============================================================================
def detect_encoding_and_delimiter(
    raw_bytes: bytes,
    override_encoding: Optional[str] = None,
    override_delimiter: Optional[str] = None,
) -> Tuple[str, str]:
    """
    Automatically guess the file's text encoding (e.g., UTF-8, Latin-1) and
    column separator (comma, semicolon, tab, or pipe) unless the user manually
    chose them in the upload dropdowns.
    """
    # Step 1: Determine text encoding
    if override_encoding and override_encoding != "auto":
        encoding = override_encoding
    else:
        # Inspect only the first 100 KB for speed
        sample = raw_bytes[:100_000]
        detected = chardet.detect(sample) if chardet else {}
        encoding = detected.get("encoding") or "utf-8"
        # utf-8-sig automatically strips invisible BOM characters from Excel CSVs
        if encoding.lower() in ("ascii", "utf-8-sig"):
            encoding = "utf-8-sig"

    # Try decoding a 50 KB sample; fall back through common encodings if needed
    sample_text = None
    for enc in [encoding, "utf-8-sig", "utf-8", "cp1252", "latin-1"]:
        try:
            sample_text = raw_bytes[:50_000].decode(enc)
            encoding = enc
            break
        except Exception:
            continue

    if sample_text is None:
        raise ValueError(
            "Unable to decode this file. Try selecting a different encoding (e.g., UTF-8 or Latin-1)."
        )

    # Step 2: Determine column delimiter
    if override_delimiter and override_delimiter != "auto":
        delimiter = "\t" if override_delimiter == "\\t" else override_delimiter
    else:
        delimiter = ","
        try:
            # Python's built-in csv.Sniffer inspects spacing/quotes to find the delimiter
            dialect = csv.Sniffer().sniff(sample_text, delimiters=",;\t|")
            delimiter = dialect.delimiter
        except Exception:
            # Fallback: count which delimiter appears most often in the header line
            first_line = next((ln for ln in sample_text.splitlines() if ln.strip()), "")
            counts = {d: first_line.count(d) for d in [",", ";", "\t", "|"]}
            best = max(counts, key=counts.get)
            if counts[best] > 0:
                delimiter = best

    return encoding, delimiter


def read_csv_safely(
    raw_bytes: bytes,
    encoding_override: Optional[str] = None,
    delimiter_override: Optional[str] = None,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Read raw CSV bytes into a pandas DataFrame and convert any technical pandas
    errors into plain-English messages for the user.
    """
    if not raw_bytes or len(raw_bytes.strip()) == 0:
        raise ValueError("The uploaded file is empty. Please upload a CSV file that contains data.")

    if len(raw_bytes) > MAX_FILE_SIZE_BYTES:
        raise ValueError(
            f"File exceeds the {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB local demo limit. "
            "Please upload a smaller CSV file."
        )

    encoding, delimiter = detect_encoding_and_delimiter(
        raw_bytes, encoding_override, delimiter_override
    )

    try:
        text_stream = io.StringIO(raw_bytes.decode(encoding, errors="replace"))
        df = pd.read_csv(
            text_stream,
            sep=delimiter,
            engine="python",
            on_bad_lines="warn",  # Skip malformed lines instead of crashing
        )
    except pd.errors.EmptyDataError:
        raise ValueError("No columns or rows could be read from this CSV file.")
    except pd.errors.ParserError as e:
        raise ValueError(
            f"Could not parse the CSV structure ({e}). Try choosing a different delimiter (Comma, Semicolon, Tab, or Pipe)."
        )
    except Exception as e:
        raise ValueError(f"Failed to read CSV file: {str(e)}")

    if df.empty or len(df.columns) == 0:
        raise ValueError("The CSV has headers or formatting issues and produced 0 usable rows.")

    # Trim extra spaces from column headers and name any blank headers safely
    df.columns = [str(c).strip() if str(c).strip() else f"Column_{i+1}" for i, c in enumerate(df.columns)]

    meta = {
        "encoding": encoding,
        "delimiter": "\\t" if delimiter == "\t" else delimiter,
        "raw_rows": int(len(df)),
        "raw_cols": int(len(df.columns)),
    }
    return df, meta


# ==============================================================================
# SECTION 2: COLUMN TYPE DETECTION & COERCION
# ==============================================================================
def classify_columns(df: pd.DataFrame) -> Dict[str, str]:
    """
    Inspect every column and classify it as:
      - 'numeric'     (ints, floats, or currency/comma strings like "$1,250.50")
      - 'datetime'    (dates/timestamps like "2026-01-15")
      - 'categorical' (text labels, regions, categories, etc.)
    """
    col_types: Dict[str, str] = {}
    for col in df.columns:
        series = df[col]

        # Already numeric in pandas (excluding True/False booleans)
        if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
            col_types[col] = "numeric"
            continue

        non_null = series.dropna()
        if len(non_null) == 0:
            col_types[col] = "categorical"
            continue

        # Check if a text column is actually numbers formatted with currency/commas
        sample_str = non_null.astype(str).head(200)
        cleaned_num = sample_str.str.replace(r"[,$₹€£%\s]", "", regex=True)
        parsed_num = pd.to_numeric(cleaned_num, errors="coerce")
        if parsed_num.notna().mean() >= 0.85:
            col_types[col] = "numeric"
            continue

        # Check if a text column represents dates (use a slightly looser threshold if the header mentions 'date'/'time')
        name_hint = any(k in col.lower() for k in ["date", "time", "day", "month", "year", "timestamp"])
        try:
            parsed_dt = pd.to_datetime(sample_str, errors="coerce", format="mixed")
            threshold = 0.70 if name_hint else 0.85
            if parsed_dt.notna().mean() >= threshold:
                col_types[col] = "datetime"
                continue
        except Exception:
            pass

        col_types[col] = "categorical"
    return col_types


def coerce_dataframe_types(df: pd.DataFrame, col_types: Dict[str, str]) -> pd.DataFrame:
    """
    Convert string-formatted numeric and date columns into true numeric/datetime
    types on a fresh copy so math, sorting, and range filters work accurately.
    """
    out = df.copy()
    for col, ctype in col_types.items():
        if ctype == "numeric" and not pd.api.types.is_numeric_dtype(out[col]):
            cleaned = out[col].astype(str).str.replace(r"[,$₹€£%\s]", "", regex=True)
            out[col] = pd.to_numeric(cleaned, errors="coerce")
        elif ctype == "datetime":
            out[col] = pd.to_datetime(out[col], errors="coerce", format="mixed")
    return out


# ==============================================================================
# SECTION 3: 3-TIER SMART NULL-VALUE POLICY & DATA QUALITY SCORECARD
# ==============================================================================
def apply_smart_cleaning(
    raw_df: pd.DataFrame,
    col_types: Dict[str, str],
    overrides: Optional[Dict[str, str]] = None,
    drop_duplicates: bool = False,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]], Dict[str, Any]]:
    """
    Non-destructive cleaning engine implementing the 3-Tier Null Policy:
      - Tier 1 (Low: <= 3 nulls or < 5%):     Keep as Null (preserves raw truth).
      - Tier 2 (Moderate: > 3 nulls, 5%-50%): Auto-fill by type:
            * Numeric -> Mean (or Median if skewed)
            * Categorical -> Mode (most frequent value)
            * Date -> Keep as Null
      - Tier 3 (High: > 50% missing):         Keep as Null & flag warning.

    Users can also override any column manually from the Cleaning Sandbox UI.
    """
    overrides = overrides or {}
    df = coerce_dataframe_types(raw_df, col_types)
    total_rows_raw = len(df)
    dup_count = int(df.duplicated().sum())

    if drop_duplicates and dup_count > 0:
        df = df.drop_duplicates().reset_index(drop=True)

    cleaning_log: List[Dict[str, Any]] = []
    rows_dropped_null = 0

    for col in df.columns:
        ctype = col_types.get(col, "categorical")
        null_count = int(df[col].isna().sum())
        null_pct = round((null_count / len(df) * 100), 2) if len(df) > 0 else 0.0
        requested_action = overrides.get(col, "auto")

        applied_action = "none"
        fill_value_display = None
        tier = "clean"
        reason = "No missing values."

        if null_count > 0:
            # Step A: Assign missingness tier
            if null_count <= 3 or null_pct < 5.0:
                tier = "low"
            elif null_pct <= 50.0:
                tier = "moderate"
            else:
                tier = "high"

            # Step B: Decide which action to run ('auto' follows the 3-tier rules)
            action = requested_action
            if action == "auto":
                if tier == "low":
                    action = "keep"
                    reason = (
                        f"Only {null_count} missing ({null_pct}%) — kept as Null to preserve authentic data."
                    )
                elif tier == "high":
                    action = "keep"
                    reason = (
                        f"High missingness ({null_pct}% > 50%) — kept as Null & flagged; imputing would distort trends."
                    )
                else:
                    # Moderate missingness: impute based on data type
                    if ctype == "numeric":
                        # If data is heavily skewed (|skew| > 1), Median is safer than Mean
                        skew_val = df[col].dropna().skew()
                        if pd.notna(skew_val) and abs(float(skew_val)) > 1.0:
                            action = "median"
                            reason = (
                                f"{null_count} missing ({null_pct}%) with skewed values → Auto-filled with Median."
                            )
                        else:
                            action = "mean"
                            reason = (
                                f"{null_count} missing ({null_pct}%) → Auto-filled with Average (Mean)."
                            )
                    elif ctype == "categorical":
                        action = "mode"
                        reason = (
                            f"{null_count} missing ({null_pct}%) → Auto-filled with Most Frequent value (Mode)."
                        )
                    else:
                        action = "keep"
                        reason = (
                            f"{null_count} missing dates ({null_pct}%) → Kept as Null (dates are not averaged)."
                        )
            else:
                reason = f"Manual override selected: {action.upper()}."

            # Step C: Execute the chosen cleaning action on the working copy
            if action == "keep":
                applied_action = "keep"
            elif action == "drop":
                before = len(df)
                df = df.dropna(subset=[col]).reset_index(drop=True)
                rows_dropped_null += before - len(df)
                applied_action = "drop"
            elif action == "mean" and ctype == "numeric":
                mean_val = df[col].mean()
                if pd.notna(mean_val):
                    fill_v = round(float(mean_val), 2)
                    df[col] = df[col].fillna(fill_v)
                    applied_action = "mean"
                    fill_value_display = str(fill_v)
                else:
                    applied_action = "keep"
            elif action == "median" and ctype == "numeric":
                med_val = df[col].median()
                if pd.notna(med_val):
                    fill_v = round(float(med_val), 2)
                    df[col] = df[col].fillna(fill_v)
                    applied_action = "median"
                    fill_value_display = str(fill_v)
                else:
                    applied_action = "keep"
            elif action == "zero" and ctype == "numeric":
                df[col] = df[col].fillna(0)
                applied_action = "zero"
                fill_value_display = "0"
            elif action == "mode":
                modes = df[col].mode(dropna=True)
                if len(modes) > 0:
                    mode_val = modes.iloc[0]
                    df[col] = df[col].fillna(mode_val)
                    applied_action = "mode"
                    fill_value_display = str(mode_val)
                else:
                    if ctype == "categorical":
                        df[col] = df[col].fillna("Unknown")
                        applied_action = "unknown"
                        fill_value_display = "Unknown"
                    else:
                        applied_action = "keep"
            elif action == "unknown" and ctype == "categorical":
                df[col] = df[col].fillna("Unknown")
                applied_action = "unknown"
                fill_value_display = "Unknown"
            elif action == "ffill":
                df[col] = df[col].ffill().bfill()
                applied_action = "ffill"
                fill_value_display = "Forward-Fill"
            else:
                applied_action = "keep"

        cleaning_log.append(
            {
                "column": col,
                "type": ctype,
                "raw_nulls": null_count,
                "raw_null_pct": null_pct,
                "remaining_nulls": int(df[col].isna().sum()),
                "tier": tier,
                "selected_mode": requested_action,
                "applied_action": applied_action,
                "fill_value": fill_value_display,
                "reason": reason,
            }
        )

    # Step D: Compute Data Quality Scorecard (0-100 score + letter grade)
    total_cells = max(1, total_rows_raw * len(raw_df.columns))
    raw_missing_cells = int(raw_df.isna().sum().sum())
    cleaned_missing_cells = int(df.isna().sum().sum())
    raw_completeness = round((1 - raw_missing_cells / total_cells) * 100, 1)
    cleaned_completeness = round(
        (1 - cleaned_missing_cells / max(1, len(df) * len(df.columns))) * 100, 1
    )

    # Deduct points for duplicate rows and severely missing (>50%) columns
    dup_penalty = min(15.0, (dup_count / max(1, total_rows_raw)) * 100)
    high_null_cols = sum(1 for item in cleaning_log if item["tier"] == "high")
    score = max(0.0, min(100.0, round(raw_completeness - dup_penalty - (high_null_cols * 5), 1)))

    if score >= 92:
        grade = "A+"
    elif score >= 85:
        grade = "A"
    elif score >= 75:
        grade = "B"
    elif score >= 60:
        grade = "C"
    else:
        grade = "D"

    scorecard = {
        "score": score,
        "grade": grade,
        "raw_completeness": raw_completeness,
        "cleaned_completeness": cleaned_completeness,
        "raw_missing_cells": raw_missing_cells,
        "cleaned_missing_cells": cleaned_missing_cells,
        "duplicate_rows": dup_count,
        "duplicates_removed": drop_duplicates and dup_count > 0,
        "rows_dropped_null": rows_dropped_null,
        "high_missing_columns": [c["column"] for c in cleaning_log if c["tier"] == "high"],
    }

    return df, cleaning_log, scorecard


# ==============================================================================
# SECTION 4: METADATA, SMART CHART RECOMMENDER & FILTERING
# ==============================================================================
def build_column_metadata(df: pd.DataFrame, col_types: Dict[str, str]) -> List[Dict[str, Any]]:
    """
    Collect min/max ranges, date bounds, and unique category lists for every
    column so the frontend can automatically build the left filter sidebar.
    """
    meta_list = []
    for col in df.columns:
        ctype = col_types.get(col, "categorical")
        s = df[col]
        info: Dict[str, Any] = {
            "name": col,
            "type": ctype,
            "null_count": int(s.isna().sum()),
            "unique_count": int(s.nunique(dropna=True)),
        }
        if ctype == "numeric":
            valid = s.dropna()
            info["min"] = safe_float(valid.min()) if len(valid) else None
            info["max"] = safe_float(valid.max()) if len(valid) else None
            info["mean"] = safe_float(valid.mean()) if len(valid) else None
            info["median"] = safe_float(valid.median()) if len(valid) else None
            info["sum"] = safe_float(valid.sum()) if len(valid) else None
        elif ctype == "datetime":
            valid = s.dropna()
            info["min_date"] = valid.min().strftime("%Y-%m-%d") if len(valid) else None
            info["max_date"] = valid.max().strftime("%Y-%m-%d") if len(valid) else None
        else:
            # Cap at top 50 categories so huge ID columns don't bloat the sidebar
            top_vals = s.dropna().astype(str).value_counts().head(50)
            info["categories"] = list(top_vals.index)
            info["top_value"] = str(top_vals.index[0]) if len(top_vals) else None
        meta_list.append(info)
    return meta_list


def recommend_charts(df: pd.DataFrame, col_types: Dict[str, str]) -> List[Dict[str, Any]]:
    """
    Suggest up to 4 suitable charts based on detected column types, each with
    a plain-English reason explaining why that chart fits the data.
    """
    num_cols = [c for c, t in col_types.items() if t == "numeric"]
    cat_cols = [c for c, t in col_types.items() if t == "categorical" and 1 < df[c].nunique() <= 25]
    dt_cols = [c for c, t in col_types.items() if t == "datetime"]

    recs: List[Dict[str, Any]] = []

    if dt_cols and num_cols:
        recs.append(
            {
                "title": f"{num_cols[0]} Trend Over Time",
                "chart_type": "line",
                "x": dt_cols[0],
                "y": num_cols[0],
                "agg": "sum",
                "reason": f"'{dt_cols[0]}' is a date column and '{num_cols[0]}' is numeric — a Line Chart clearly reveals trends, seasonality, and spikes over time.",
            }
        )

    if cat_cols and num_cols:
        recs.append(
            {
                "title": f"{num_cols[0]} by {cat_cols[0]}",
                "chart_type": "bar",
                "x": cat_cols[0],
                "y": num_cols[0],
                "agg": "sum",
                "reason": f"Comparing numeric '{num_cols[0]}' across '{cat_cols[0]}' categories works best as a Bar Chart so top performers stand out instantly.",
            }
        )

    if len(num_cols) >= 2:
        recs.append(
            {
                "title": f"{num_cols[0]} vs {num_cols[1]} Relationship",
                "chart_type": "scatter",
                "x": num_cols[0],
                "y": num_cols[1],
                "agg": "none",
                "reason": f"Both '{num_cols[0]}' and '{num_cols[1]}' are numeric — a Scatter Plot reveals correlations, clusters, and outliers.",
            }
        )

    if num_cols:
        recs.append(
            {
                "title": f"Distribution of {num_cols[0]}",
                "chart_type": "histogram",
                "x": num_cols[0],
                "y": None,
                "agg": "count",
                "reason": f"A Histogram shows how '{num_cols[0]}' values are distributed and highlights skewness or unusual clusters.",
            }
        )

    if cat_cols:
        target_y = num_cols[0] if num_cols else None
        recs.append(
            {
                "title": f"Share by {cat_cols[0]}",
                "chart_type": "pie",
                "x": cat_cols[0],
                "y": target_y,
                "agg": "sum" if target_y else "count",
                "reason": f"'{cat_cols[0]}' has {df[cat_cols[0]].nunique()} distinct groups — a Donut Chart quickly visualizes proportional share.",
            }
        )

    return recs[:4]


def apply_filters(
    df: pd.DataFrame,
    col_types: Dict[str, str],
    filters: Optional[Dict[str, Any]] = None,
    query_expr: Optional[str] = None,
    drilldown: Optional[Dict[str, Any]] = None,
) -> Tuple[pd.DataFrame, Optional[str]]:
    """
    Filter the cleaned DataFrame in 5 sequential layers:
      1. Sidebar category checkboxes
      2. Sidebar numeric min/max ranges
      3. Sidebar date start/end ranges
      4. Click-to-drill-down selection from a Plotly chart
      5. Optional pandas `df.query(...)` expression from Query Mode
    """
    filtered = df.copy()
    filters = filters or {}

    # 1. Category filters: { col: [val1, val2] }
    for col, values in filters.get("categories", {}).items():
        if col in filtered.columns and values:
            filtered = filtered[filtered[col].astype(str).isin([str(v) for v in values])]

    # 2. Numeric range filters: { col: { min: x, max: y } }
    for col, bounds in filters.get("numeric", {}).items():
        if col in filtered.columns and col_types.get(col) == "numeric":
            if bounds.get("min") is not None and bounds.get("min") != "":
                filtered = filtered[filtered[col] >= float(bounds["min"])]
            if bounds.get("max") is not None and bounds.get("max") != "":
                filtered = filtered[filtered[col] <= float(bounds["max"])]

    # 3. Date range filters: { col: { start: 'YYYY-MM-DD', end: 'YYYY-MM-DD' } }
    for col, bounds in filters.get("dates", {}).items():
        if col in filtered.columns and col_types.get(col) == "datetime":
            if bounds.get("start"):
                filtered = filtered[filtered[col] >= pd.to_datetime(bounds["start"])]
            if bounds.get("end"):
                filtered = filtered[filtered[col] <= pd.to_datetime(bounds["end"])]

    # 4. Click-to-drill-down filter (triggered when user clicks a bar/slice/point)
    if drilldown and drilldown.get("column") in filtered.columns and drilldown.get("value") is not None:
        dcol = drilldown["column"]
        dval = str(drilldown["value"])
        if col_types.get(dcol) == "datetime":
            filtered = filtered[filtered[dcol].dt.strftime("%Y-%m-%d") == dval[:10]]
        else:
            filtered = filtered[filtered[dcol].astype(str) == dval]

    # 5. Free-Explore / Query mode expression (returns syntax error without crashing)
    query_error = None
    if query_expr and query_expr.strip():
        try:
            filtered = filtered.query(query_expr.strip(), engine="python")
        except Exception as e:
            query_error = f"Query syntax error: {str(e)}"

    return filtered, query_error


# ==============================================================================
# SECTION 5: KPIS, PLOTLY CHARTS, CORRELATIONS & AUTO-INSIGHTS
# ==============================================================================
def compute_kpis(
    full_df: pd.DataFrame,
    filtered_df: pd.DataFrame,
    col_types: Dict[str, str],
    metric_col: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Calculate top-level KPI cards (Active Rows, Total, Average, Min/Max/Median)
    with percentage deltas comparing the filtered slice against the full dataset.
    """
    num_cols = [c for c, t in col_types.items() if t == "numeric"]
    if not metric_col or metric_col not in num_cols:
        metric_col = num_cols[0] if num_cols else None

    full_rows = len(full_df)
    filt_rows = len(filtered_df)
    row_pct = round((filt_rows / full_rows * 100), 1) if full_rows > 0 else 0.0

    kpis: Dict[str, Any] = {
        "metric_column": metric_col,
        "row_count": filt_rows,
        "full_row_count": full_rows,
        "row_share_pct": row_pct,
        "column_count": len(full_df.columns),
        "cards": [
            {
                "label": "Active Rows",
                "value": f"{filt_rows:,}",
                "delta": f"{row_pct}% of {full_rows:,}",
                "delta_type": "neutral",
            }
        ],
    }

    if metric_col and filt_rows > 0:
        f_ser = filtered_df[metric_col].dropna()
        a_ser = full_df[metric_col].dropna()
        if len(f_ser) > 0 and len(a_ser) > 0:
            def pct_diff(curr, base):
                if base == 0:
                    return 0.0
                return round(((curr - base) / abs(base)) * 100, 1)

            f_sum, a_sum = float(f_ser.sum()), float(a_ser.sum())
            f_mean, a_mean = float(f_ser.mean()), float(a_ser.mean())
            f_min, f_max = float(f_ser.min()), float(f_ser.max())
            f_med = float(f_ser.median())

            mean_delta = pct_diff(f_mean, a_mean)
            sum_share = round((f_sum / a_sum * 100), 1) if a_sum != 0 else 0.0

            kpis["cards"].extend(
                [
                    {
                        "label": f"Total {metric_col}",
                        "value": f"{f_sum:,.2f}",
                        "delta": f"{sum_share}% of total",
                        "delta_type": "positive" if sum_share >= 50 else "neutral",
                    },
                    {
                        "label": f"Average {metric_col}",
                        "value": f"{f_mean:,.2f}",
                        "delta": f"{'+' if mean_delta >= 0 else ''}{mean_delta}% vs overall",
                        "delta_type": "positive" if mean_delta > 0 else ("negative" if mean_delta < 0 else "neutral"),
                    },
                    {
                        "label": f"Min / Max {metric_col}",
                        "value": f"{f_min:,.2f} – {f_max:,.2f}",
                        "delta": f"Median: {f_med:,.2f}",
                        "delta_type": "neutral",
                    },
                ]
            )
    return kpis


def build_chart_payload(
    df: pd.DataFrame,
    col_types: Dict[str, str],
    chart_type: str,
    x_col: Optional[str],
    y_col: Optional[str] = None,
    color_col: Optional[str] = None,
    agg: str = "sum",
) -> Dict[str, Any]:
    """
    Validate that the chosen columns fit the selected chart type, aggregate the
    data with pandas, and return Plotly.js-ready `traces` + axis labels.
    """
    if df.empty:
        return {"error": "No rows match your current filters. Adjust or reset filters to view charts."}

    if not x_col or x_col not in df.columns:
        return {"error": "Please select a valid X-axis column."}

    x_type = col_types.get(x_col, "categorical")
    y_type = col_types.get(y_col, "categorical") if y_col and y_col in df.columns else None

    # Guardrails: explain invalid column combinations in plain English
    if chart_type in ("scatter",) and (x_type != "numeric" or y_type != "numeric"):
        return {
            "error": f"Scatter Plot requires two numeric columns. '{x_col}' is {x_type} and '{y_col or 'None'}' is {y_type or 'unselected'}. Try a Bar Chart instead."
        }
    if chart_type == "histogram" and x_type != "numeric":
        return {
            "error": f"Histogram works best on a numeric column, but '{x_col}' is {x_type}. Switch to a Bar Chart to count categories."
        }
    if chart_type in ("bar", "line", "area", "pie") and y_col and y_type != "numeric" and agg != "count":
        return {
            "error": f"Cannot compute '{agg}' on non-numeric column '{y_col}'. Select a numeric Y column or switch aggregation to Count."
        }

    agg_map = {"sum": "sum", "mean": "mean", "median": "median", "count": "count", "min": "min", "max": "max"}
    agg_func = agg_map.get(agg, "sum")

    traces = []
    title = f"{x_col}"
    reasoning = ""

    if chart_type == "histogram":
        vals = df[x_col].dropna().tolist()
        traces.append({"type": "histogram", "x": vals, "name": x_col})
        title = f"Distribution of {x_col}"
        reasoning = f"Showing frequency distribution of numeric column '{x_col}' across {len(vals):,} values."

    elif chart_type == "box":
        if y_col and y_type == "numeric" and x_type == "categorical":
            for grp, gdf in df.groupby(x_col, dropna=True):
                traces.append({"type": "box", "y": gdf[y_col].dropna().tolist(), "name": str(grp)})
            title = f"{y_col} Spread by {x_col}"
            reasoning = f"Box Plot compares quartiles, medians, and outliers of '{y_col}' across '{x_col}'."
        elif x_type == "numeric":
            traces.append({"type": "box", "y": df[x_col].dropna().tolist(), "name": x_col})
            title = f"Spread & Outliers of {x_col}"
            reasoning = f"Box Plot highlights the median, IQR, and potential outliers in '{x_col}'."
        else:
            return {"error": "Box Plot requires a numeric column (either on X, or Category on X + Numeric on Y)."}

    elif chart_type == "scatter":
        sub = df[[c for c in [x_col, y_col, color_col] if c and c in df.columns]].dropna()
        if color_col and color_col in sub.columns:
            for grp, gdf in sub.groupby(color_col):
                traces.append(
                    {
                        "type": "scatter",
                        "mode": "markers",
                        "x": gdf[x_col].tolist(),
                        "y": gdf[y_col].tolist(),
                        "name": str(grp),
                        "marker": {"size": 9, "opacity": 0.8},
                    }
                )
        else:
            traces.append(
                {
                    "type": "scatter",
                    "mode": "markers",
                    "x": sub[x_col].tolist(),
                    "y": sub[y_col].tolist(),
                    "name": f"{x_col} vs {y_col}",
                    "marker": {"size": 9, "opacity": 0.8},
                }
            )
        title = f"{y_col} vs {x_col}"
        reasoning = f"Plotting {len(sub):,} pairs of '{x_col}' and '{y_col}' to spot correlations and outliers."

    elif chart_type == "pie":
        if y_col and y_type == "numeric" and agg_func != "count":
            grouped = df.groupby(x_col, dropna=False)[y_col].agg(agg_func).reset_index()
            grouped[x_col] = grouped[x_col].fillna("Missing (Null)").astype(str)
            grouped = grouped.sort_values(y_col, ascending=False).head(15)
            labels = grouped[x_col].tolist()
            values = [safe_float(v) or 0 for v in grouped[y_col].tolist()]
            title = f"{agg_func.title()} of {y_col} by {x_col}"
        else:
            vc = df[x_col].fillna("Missing (Null)").astype(str).value_counts().head(15)
            labels = vc.index.tolist()
            values = [int(v) for v in vc.values.tolist()]
            title = f"Row Share by {x_col}"
        traces.append({"type": "pie", "labels": labels, "values": values, "hole": 0.45})
        reasoning = f"Donut chart showing proportional share of top {len(labels)} groups in '{x_col}'."

    else:
        # Bar, Line, and Area charts share the same grouping logic
        work = df.copy()
        if x_type == "datetime":
            work = work.dropna(subset=[x_col]).sort_values(x_col)
            work["_x_key"] = work[x_col].dt.strftime("%Y-%m-%d")
        else:
            work["_x_key"] = work[x_col].fillna("Missing (Null)").astype(str)

        plotly_type = "bar" if chart_type == "bar" else "scatter"
        mode = "lines+markers" if chart_type in ("line", "area") else None
        fill = "tozeroy" if chart_type == "area" else None

        # If a Color/Group-By column is chosen, create one trace per group
        if color_col and color_col in work.columns and color_col != x_col:
            for grp, gdf in work.groupby(color_col, dropna=False):
                grp_name = "Missing" if pd.isna(grp) else str(grp)
                if y_col and y_type == "numeric" and agg_func != "count":
                    g = gdf.groupby("_x_key", sort=(x_type == "datetime"))[y_col].agg(agg_func).reset_index()
                    y_vals = [safe_float(v) for v in g[y_col].tolist()]
                else:
                    g = gdf.groupby("_x_key", sort=(x_type == "datetime")).size().reset_index(name="count")
                    y_vals = [int(v) for v in g["count"].tolist()]
                trace = {"type": plotly_type, "x": g["_x_key"].tolist(), "y": y_vals, "name": grp_name}
                if mode:
                    trace["mode"] = mode
                if fill:
                    trace["fill"] = fill
                traces.append(trace)
        else:
            # Single-series chart (capped at top 30 categories for readability)
            if y_col and y_type == "numeric" and agg_func != "count":
                g = work.groupby("_x_key", sort=(x_type == "datetime"))[y_col].agg(agg_func).reset_index()
                if x_type != "datetime":
                    g = g.sort_values(y_col, ascending=False).head(30)
                y_vals = [safe_float(v) for v in g[y_col].tolist()]
                title = f"{agg_func.title()} of {y_col} by {x_col}"
            else:
                g = work.groupby("_x_key", sort=(x_type == "datetime")).size().reset_index(name="count")
                if x_type != "datetime":
                    g = g.sort_values("count", ascending=False).head(30)
                y_vals = [int(v) for v in g["count"].tolist()]
                title = f"Record Count by {x_col}"

            trace = {"type": plotly_type, "x": g["_x_key"].tolist(), "y": y_vals, "name": y_col or "Count"}
            if mode:
                trace["mode"] = mode
            if fill:
                trace["fill"] = fill
            traces.append(trace)

        reasoning = (
            f"Aggregating '{y_col or 'Records'}' ({agg_func}) grouped by '{x_col}' ({x_type}). "
            "Click any bar or point to drill down into the matching raw rows."
        )

    return {
        "traces": traces,
        "title": title,
        "x_label": x_col,
        "y_label": y_col if (y_col and agg_func != "count") else "Count",
        "reasoning": reasoning,
        "chart_type": chart_type,
    }


def compute_correlations(df: pd.DataFrame, col_types: Dict[str, str]) -> Dict[str, Any]:
    """Compute Pearson correlation matrix (-1 to +1) and rank the strongest column pairs."""
    num_cols = [c for c, t in col_types.items() if t == "numeric"]
    if len(num_cols) < 2:
        return {"columns": num_cols, "matrix": [], "pairs": []}

    corr = df[num_cols].corr(numeric_only=True).fillna(0.0).round(3)
    pairs = []
    # Loop over the upper triangle only (j > i) so each pair is listed once
    for i in range(len(num_cols)):
        for j in range(i + 1, len(num_cols)):
            val = float(corr.iloc[i, j])
            strength = (
                "Very Strong" if abs(val) >= 0.8 else
                "Strong" if abs(val) >= 0.6 else
                "Moderate" if abs(val) >= 0.35 else
                "Weak"
            )
            direction = "positive" if val >= 0 else "negative"
            pairs.append(
                {
                    "col1": num_cols[i],
                    "col2": num_cols[j],
                    "r": round(val, 3),
                    "strength": strength,
                    "direction": direction,
                    "summary": f"{strength} {direction} relationship (r = {val:+.2f}) between {num_cols[i]} and {num_cols[j]}.",
                }
            )
    pairs.sort(key=lambda x: abs(x["r"]), reverse=True)
    return {
        "columns": num_cols,
        "matrix": corr.values.tolist(),
        "pairs": pairs[:6],
    }


def generate_auto_insights(
    df: pd.DataFrame,
    col_types: Dict[str, str],
    scorecard: Dict[str, Any],
    cleaning_log: List[Dict[str, Any]],
    correlations: Dict[str, Any],
) -> List[Dict[str, str]]:
    """
    Generate plain-English executive insights locally using statistical rules
    (Data Quality, Top Category, Strongest Correlation, and IQR Outlier check).
    """
    insights: List[Dict[str, str]] = []
    num_cols = [c for c, t in col_types.items() if t == "numeric"]
    cat_cols = [c for c, t in col_types.items() if t == "categorical" and df[c].nunique() > 1]

    # 1. Data Quality & Null Policy Insight
    auto_filled = [c for c in cleaning_log if c["applied_action"] in ("mean", "median", "mode")]
    high_null = [c for c in cleaning_log if c["tier"] == "high"]
    if auto_filled:
        names = ", ".join(f"{c['column']} ({c['applied_action']})" for c in auto_filled[:3])
        insights.append(
            {
                "icon": "sparkles",
                "title": "Smart Null Imputation Applied",
                "text": f"Data Quality Grade is {scorecard['grade']} ({scorecard['score']}/100). Auto-imputed moderate missing values in: {names}.",
            }
        )
    else:
        insights.append(
            {
                "icon": "shield",
                "title": f"Data Quality Grade: {scorecard['grade']} ({scorecard['score']}/100)",
                "text": f"Dataset completeness is {scorecard['cleaned_completeness']}% with {scorecard['duplicate_rows']} duplicate rows detected.",
            }
        )

    if high_null:
        insights.append(
            {
                "icon": "alert",
                "title": "High-Missingness Warning",
                "text": f"{', '.join(c['column'] for c in high_null)} exceeded 50% missing values and was intentionally kept as Null to prevent artificial bias.",
            }
        )

    # 2. Top Category Driver
    if cat_cols and num_cols and not df.empty:
        c0, n0 = cat_cols[0], num_cols[0]
        grp = df.groupby(c0, dropna=True)[n0].sum().sort_values(ascending=False)
        if len(grp) > 0 and grp.sum() != 0:
            top_cat = grp.index[0]
            top_val = float(grp.iloc[0])
            share = round((top_val / float(grp.sum())) * 100, 1)
            insights.append(
                {
                    "icon": "trophy",
                    "title": f"Top Performer in {c0}",
                    "text": f"'{top_cat}' leads {n0} with {top_val:,.2f} ({share}% of the active total).",
                }
            )

    # 3. Strongest Correlation
    if correlations.get("pairs"):
        top_pair = correlations["pairs"][0]
        if abs(top_pair["r"]) >= 0.35:
            insights.append(
                {
                    "icon": "link",
                    "title": "Key Numeric Relationship",
                    "text": top_pair["summary"],
                }
            )

    # 4. Outlier Detection using the standard Interquartile Range (1.5 * IQR) rule
    if num_cols and len(df) >= 8:
        n0 = num_cols[0]
        s = df[n0].dropna()
        if len(s) >= 8:
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            outliers = s[(s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)]
            if len(outliers) > 0:
                insights.append(
                    {
                        "icon": "activity",
                        "title": f"Outliers Detected in {n0}",
                        "text": f"Found {len(outliers)} statistical outlier(s) in '{n0}' (outside IQR bounds). Consider using Median instead of Mean for comparisons.",
                    }
                )

    return insights


# ==============================================================================
# SECTION 6: TABLE PREVIEW & EXECUTIVE HTML REPORT EXPORT
# ==============================================================================
def format_preview_rows(df: pd.DataFrame, limit: int = 100) -> List[Dict[str, Any]]:
    """
    Convert the first `limit` rows into JSON-safe strings, replacing missing
    values with the literal text 'NULL' so the UI can highlight them with a badge.
    """
    sub = df.head(limit).copy()
    for col in sub.columns:
        if pd.api.types.is_datetime64_any_dtype(sub[col]):
            sub[col] = sub[col].dt.strftime("%Y-%m-%d").fillna("NULL")
        else:
            sub[col] = sub[col].apply(
                lambda x: "NULL" if pd.isna(x) else (round(float(x), 3) if isinstance(x, (float, np.floating)) else str(x))
            )
    return sub.to_dict(orient="records")


def generate_executive_html_report(
    filename: str,
    kpis: Dict[str, Any],
    scorecard: Dict[str, Any],
    cleaning_log: List[Dict[str, Any]],
    insights: List[Dict[str, str]],
    preview_rows: List[Dict[str, Any]],
) -> str:
    """Assemble a self-contained, print-ready HTML summary report with inline CSS."""
    now_str = datetime.now().strftime("%B %d, %Y %I:%M %p")
    kpi_html = "".join(
        f"""<div class="card">
            <div class="label">{c['label']}</div>
            <div class="val">{c['value']}</div>
            <div class="delta">{c['delta']}</div>
        </div>"""
        for c in kpis.get("cards", [])
    )
    insights_html = "".join(
        f"<li><strong>{i['title']}:</strong> {i['text']}</li>" for i in insights
    )
    cleaning_rows = "".join(
        f"""<tr>
            <td>{c['column']}</td>
            <td>{c['type']}</td>
            <td>{c['raw_nulls']} ({c['raw_null_pct']}%)</td>
            <td>{c['applied_action'].upper()}</td>
            <td>{c['fill_value'] or '—'}</td>
            <td>{c['reason']}</td>
        </tr>"""
        for c in cleaning_log
    )

    sample_headers = list(preview_rows[0].keys()) if preview_rows else []
    th_html = "".join(f"<th>{h}</th>" for h in sample_headers)
    tr_html = "".join(
        "<tr>" + "".join(f"<td>{r.get(h, '')}</td>" for h in sample_headers) + "</tr>"
        for r in preview_rows[:15]
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Executive Summary Report — {filename}</title>
<style>
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; color: #0f172a; background: #f8fafc; margin: 0; padding: 32px; }}
  .container {{ max-width: 1050px; margin: 0 auto; background: #fff; padding: 36px; border-radius: 16px; box-shadow: 0 10px 30px rgba(15,23,42,0.08); }}
  header {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid #e2e8f0; padding-bottom: 16px; margin-bottom: 24px; }}
  h1 {{ margin: 0; font-size: 24px; color: #0f172a; }}
  .meta {{ color: #64748b; font-size: 13px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 28px; }}
  .card {{ background: #f1f5f9; padding: 16px; border-radius: 12px; border-left: 4px solid #6366f1; }}
  .card .label {{ font-size: 12px; text-transform: uppercase; color: #475569; font-weight: 600; }}
  .card .val {{ font-size: 22px; font-weight: 700; margin: 6px 0 4px; }}
  .card .delta {{ font-size: 12px; color: #64748b; }}
  h2 {{ font-size: 17px; margin: 28px 0 12px; color: #1e293b; border-left: 4px solid #6366f1; padding-left: 10px; }}
  ul {{ padding-left: 20px; line-height: 1.7; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; margin-top: 8px; }}
  th, td {{ border: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; }}
  th {{ background: #f1f5f9; font-weight: 600; }}
  .footer {{ margin-top: 32px; font-size: 12px; color: #94a3b8; text-align: center; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1>Executive Data Summary</h1>
      <div class="meta">Dataset: <strong>{filename}</strong> | Quality Grade: <strong>{scorecard['grade']} ({scorecard['score']}/100)</strong></div>
    </div>
    <div class="meta">Generated on {now_str}</div>
  </header>

  <div class="grid">{kpi_html}</div>

  <h2>Automated Insights</h2>
  <ul>{insights_html}</ul>

  <h2>Null-Value Handling & Data Cleaning Audit</h2>
  <table>
    <thead><tr><th>Column</th><th>Type</th><th>Raw Nulls</th><th>Action Applied</th><th>Fill Value</th><th>Policy Reason</th></tr></thead>
    <tbody>{cleaning_rows}</tbody>
  </table>

  <h2>Sample Filtered Records (First 15 Rows)</h2>
  <div style="overflow-x:auto;">
    <table>
      <thead><tr>{th_html}</tr></thead>
      <tbody>{tr_html}</tbody>
    </table>
  </div>

  <div class="footer">Generated by CSV Studio — Interactive Python Data Dashboard (Read-Only Analysis)</div>
</div>
</body>
</html>"""
