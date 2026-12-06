/* ==========================================================================
   app.js — Frontend Dashboard Controller
   ==========================================================================*/

// Central application state (single source of truth for the browser UI)
const state = {
  sessionId: null,                                   // Unique ID returned by Flask on upload
  filename: null,                                    // Active CSV filename
  columns: [],                                       // Column metadata (types, min/max, categories)
  cleaningLog: [],                                   // Per-column null-handling report
  scorecard: null,                                   // Data Quality Grade (0-100)
  overrides: {},                                     // Manual Sandbox overrides { col: "median" }
  dropDuplicates: false,                             // Whether exact duplicate rows are removed
  filters: { categories: {}, numeric: {}, dates: {} }, // Active sidebar filters
  drilldown: null,                                   // Active chart-click filter { column, value }
  queryExpr: "",                                     // Optional pandas df.query string
  mode: "guided",                                    // "guided" or "query"
  chart: { chart_type: "bar", x: null, y: null, color: "", agg: "sum" },
  metricCol: null,                                   // Selected numeric column for KPI cards
  previewRows: [],                                   // First 100 matching rows for the Data Table
  correlations: null,                                // Correlation matrix + top pairs
  lastChartPayload: null,                            // Cached chart data (for theme/resize redraws)
};

// Shorthand helper: $("chartX") is identical to document.getElementById("chartX")
const $ = (id) => document.getElementById(id);

function showLoader(show) {
  $("loaderOverlay").classList.toggle("hidden", !show);
}

// Show a brief floating notification in the bottom-right corner
function toast(msg) {
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = msg;
  $("toastContainer").appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

// Return Plotly colors that match the active Light or Dark theme
function getPlotlyTheme() {
  const isDark = document.documentElement.getAttribute("data-theme") === "dark";
  return {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { color: isDark ? "#e5e7eb" : "#1f2937", family: "Inter, sans-serif", size: 12 },
    gridcolor: isDark ? "rgba(156,163,175,0.14)" : "rgba(15,23,42,0.08)",
    colorway: ["#2563eb", "#0d9488", "#d97706", "#7c3aed", "#dc2626", "#059669", "#4f46e5"],
  };
}

// Entry point: runs once the HTML page finishes loading
document.addEventListener("DOMContentLoaded", () => {
  loadSampleList();
  wireEvents();
});

// Fetch the list of built-in CSVs from /api/samples and render clickable cards
async function loadSampleList() {
  try {
    const res = await fetch("/api/samples");
    const data = await res.json();
    const wrap = $("sampleCards");
    wrap.innerHTML = "";
    (data.samples || []).forEach((s) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sample-card";
      btn.innerHTML = `
        <div>
          <strong>${s.label}</strong>
          <span class="mono">${s.id} &middot; ${s.size_kb} KB</span>
        </div>
        <span class="sample-arrow">&rarr;</span>
      `;
      btn.addEventListener("click", () => loadSampleDataset(s.id));
      wrap.appendChild(btn);
    });
  } catch (e) {
    console.error(e);
  }
}

// Attach all click, change, drag-and-drop, and keyboard listeners
function wireEvents() {
  // 1. Light / Dark theme toggle (also redraws Plotly charts so text stays readable)
  $("btnTheme").addEventListener("click", () => {
    const curr = document.documentElement.getAttribute("data-theme");
    const next = curr === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    $("themeIcon").innerHTML =
      next === "dark"
        ? '<circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>'
        : '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>';
    if (state.lastChartPayload) renderMainChart(state.lastChartPayload);
    if (state.correlations) renderCorrelations(state.correlations);
  });

  // 2. Drag-and-drop CSV upload zone + hidden file input
  const dz = $("dropZone");
  const fileInput = $("csvFileInput");
  $("btnBrowse").addEventListener("click", (e) => { e.stopPropagation(); fileInput.click(); });
  dz.addEventListener("click", (e) => {
    // Ignore clicks on the Encoding/Delimiter dropdowns inside the drop zone
    if (e.target.tagName !== "SELECT" && e.target.tagName !== "OPTION") fileInput.click();
  });
  dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("drag-over"); });
  dz.addEventListener("dragleave", () => dz.classList.remove("drag-over"));
  dz.addEventListener("drop", (e) => {
    e.preventDefault();
    dz.classList.remove("drag-over");
    if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
  });
  fileInput.addEventListener("change", () => {
    if (fileInput.files.length) uploadFile(fileInput.files[0]);
    fileInput.value = "";
  });

  // 3. Return to the upload screen
  $("btnNewUpload").addEventListener("click", () => {
    $("workspaceView").classList.add("hidden");
    $("landingView").classList.remove("hidden");
    ["activeFilePill", "modeToggleGroup", "btnExportCsv", "btnExportReport", "btnNewUpload"].forEach((id) =>
      $(id).classList.add("hidden")
    );
  });

  // 4. Guided vs. Query Mode segmented control
  document.querySelectorAll(".seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".seg-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.mode = btn.dataset.mode;
      $("queryBar").classList.toggle("hidden", state.mode !== "query");
    });
  });

  // 5. Workspace tab switching
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });
  $("btnOpenSandbox").addEventListener("click", () => switchTab("sandbox"));

  // 6. Chart builder dropdowns (re-queries /api/analyze on every change)
  ["chartType", "chartX", "chartY", "chartColor", "chartAgg"].forEach((id) => {
    $(id).addEventListener("change", () => {
      state.chart = {
        chart_type: $("chartType").value,
        x: $("chartX").value,
        y: $("chartY").value || null,
        color: $("chartColor").value || null,
        agg: $("chartAgg").value,
      };
      refreshAnalysis();
    });
  });

  $("kpiMetricSelect").addEventListener("change", () => {
    state.metricCol = $("kpiMetricSelect").value;
    refreshAnalysis();
  });

  // 7. Pandas Query Mode input (button click or Enter key)
  $("btnRunQuery").addEventListener("click", () => {
    state.queryExpr = $("queryInput").value;
    refreshAnalysis();
  });
  $("queryInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      state.queryExpr = $("queryInput").value;
      refreshAnalysis();
    }
  });
  $("btnClearQuery").addEventListener("click", () => {
    $("queryInput").value = "";
    state.queryExpr = "";
    $("queryError").classList.add("hidden");
    refreshAnalysis();
  });

  // 8. Reset all sidebar filters, drill-down, and query
  $("btnResetFilters").addEventListener("click", () => {
    state.filters = { categories: {}, numeric: {}, dates: {} };
    state.drilldown = null;
    state.queryExpr = "";
    $("queryInput").value = "";
    $("drilldownPill").classList.add("hidden");
    renderFiltersSidebar();
    refreshAnalysis();
    toast("Filters reset");
  });

  $("btnClearDrilldown").addEventListener("click", () => {
    state.drilldown = null;
    $("drilldownPill").classList.add("hidden");
    refreshAnalysis();
  });

  // 9. Cleaning Sandbox controls
  $("toggleDropDuplicates").addEventListener("change", (e) => {
    state.dropDuplicates = e.target.checked;
    applyCleaningChanges();
  });
  $("btnResetCleaning").addEventListener("click", () => {
    state.overrides = {};
    state.dropDuplicates = false;
    applyCleaningChanges();
    toast("Reset all columns to Auto policy");
  });

  // 10. Instant client-side search on the Data Table preview
  $("tableSearch").addEventListener("input", () => renderPreviewTable(state.previewRows));

  // 11. Export buttons (Cleaned CSV, Executive HTML Report, Chart PNG)
  $("btnExportCsv").addEventListener("click", () => exportFile("/api/export/csv", `cleaned_${state.filename}`));
  $("btnExportReport").addEventListener("click", () => exportFile("/api/export/report", `summary_report_${state.filename.replace(/\.csv$/i, "")}.html`));
  $("btnDownloadChart").addEventListener("click", () => {
    Plotly.downloadImage("plotlyChart", { format: "png", width: 1200, height: 650, filename: "dashboard_chart" });
  });
}

function switchTab(tabName) {
  document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));
  document.querySelectorAll(".tab-pane").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
  // Plotly needs a resize nudge when its container changes from display:none to visible
  if (tabName === "explorer" && state.lastChartPayload) {
    setTimeout(() => Plotly.Plots.resize("plotlyChart"), 60);
  }
  if (tabName === "correlations" && state.correlations) {
    setTimeout(() => renderCorrelations(state.correlations), 60);
  }
}

/* -------------------- Upload & Sample Loading -------------------- */
async function uploadFile(file) {
  $("uploadError").classList.add("hidden");
  showLoader(true);
  const fd = new FormData();
  fd.append("file", file);
  fd.append("encoding", $("encodingSelect").value);
  fd.append("delimiter", $("delimiterSelect").value);

  try {
    const res = await fetch("/api/upload", { method: "POST", body: fd });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Upload failed.");
    hydrateWorkspace(data);
    toast(`Loaded ${data.filename} (${data.file_meta.raw_rows.toLocaleString()} rows)`);
  } catch (err) {
    $("uploadError").textContent = err.message;
    $("uploadError").classList.remove("hidden");
  } finally {
    showLoader(false);
  }
}

async function loadSampleDataset(sampleId) {
  $("uploadError").classList.add("hidden");
  showLoader(true);
  try {
    const res = await fetch(`/api/load-sample/${encodeURIComponent(sampleId)}`, { method: "POST" });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Could not load sample.");
    hydrateWorkspace(data);
    toast(`Loaded ${data.filename}`);
  } catch (err) {
    $("uploadError").textContent = err.message;
    $("uploadError").classList.remove("hidden");
  } finally {
    showLoader(false);
  }
}

/* -------------------- Populate the Full Workspace -------------------- */
function hydrateWorkspace(data) {
  // Save backend response into central state
  state.sessionId = data.session_id;
  state.filename = data.filename;
  state.columns = data.columns;
  state.cleaningLog = data.cleaning_log;
  state.scorecard = data.scorecard;
  state.dropDuplicates = data.drop_duplicates;
  state.filters = { categories: {}, numeric: {}, dates: {} };
  state.drilldown = null;
  state.correlations = data.correlations;
  state.previewRows = data.preview;

  // Switch from Landing screen to Dashboard Workspace
  $("landingView").classList.add("hidden");
  $("workspaceView").classList.remove("hidden");
  ["activeFilePill", "modeToggleGroup", "btnExportCsv", "btnExportReport", "btnNewUpload"].forEach((id) =>
    $(id).classList.remove("hidden")
  );
  $("activeFileName").textContent = data.filename;
  $("activeFileMeta").textContent = `${data.file_meta.raw_rows} rows · ${data.file_meta.raw_cols} cols`;

  // Render every UI section
  populateColumnSelectors();
  renderFiltersSidebar();
  renderCleaningBanner();
  renderKPIs(data.kpis);
  renderRecommendations(data.recommendations);
  renderSandbox(data.scorecard, data.cleaning_log);
  renderInsights(data.insights);
  renderPreviewTable(data.preview);
  renderCorrelations(data.correlations);

  // Sync chart dropdowns to the #1 recommended chart
  if (data.recommendations && data.recommendations.length > 0) {
    const r0 = data.recommendations[0];
    state.chart = { chart_type: r0.chart_type, x: r0.x, y: r0.y || "", color: "", agg: r0.agg };
    syncChartSelects();
  }
  if (data.default_chart) {
    state.lastChartPayload = data.default_chart;
    renderMainChart(data.default_chart);
  }
}

function populateColumnSelectors() {
  const allCols = state.columns.map((c) => c.name);
  const numCols = state.columns.filter((c) => c.type === "numeric").map((c) => c.name);
  const catCols = state.columns.filter((c) => c.type === "categorical").map((c) => c.name);

  const fillSel = (id, list, includeNone = false) => {
    const el = $(id);
    el.innerHTML = includeNone ? `<option value="">None</option>` : "";
    list.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c;
      opt.textContent = c;
      el.appendChild(opt);
    });
  };

  fillSel("chartX", allCols, false);
  fillSel("chartY", allCols, true);
  fillSel("chartColor", catCols, true);
  fillSel("kpiMetricSelect", numCols.length ? numCols : allCols, false);
  state.metricCol = numCols[0] || allCols[0] || null;
}

function syncChartSelects() {
  $("chartType").value = state.chart.chart_type || "bar";
  if (state.chart.x) $("chartX").value = state.chart.x;
  $("chartY").value = state.chart.y || "";
  $("chartColor").value = state.chart.color || "";
  $("chartAgg").value = state.chart.agg || "sum";
}

/* -------------------- Dynamic Sidebar Filter Builder -------------------- */
function renderFiltersSidebar() {
  const container = $("filtersContainer");
  container.innerHTML = "";

  // Build the right control for each column type (checkboxes, min/max, or dates)
  state.columns.forEach((col) => {
    const group = document.createElement("div");
    group.className = "filter-group";

    if (col.type === "categorical" && col.categories && col.categories.length > 0 && col.categories.length <= 25) {
      group.innerHTML = `<div class="filter-label"><span>${col.name}</span><span>${col.unique_count}</span></div>`;
      const list = document.createElement("div");
      list.className = "cat-list";
      col.categories.forEach((val) => {
        const lbl = document.createElement("label");
        lbl.className = "cat-check";
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.value = val;
        cb.addEventListener("change", () => {
          const checked = Array.from(list.querySelectorAll("input:checked")).map((i) => i.value);
          if (checked.length) state.filters.categories[col.name] = checked;
          else delete state.filters.categories[col.name];
          refreshAnalysis();
        });
        lbl.appendChild(cb);
        lbl.appendChild(document.createTextNode(val));
        list.appendChild(lbl);
      });
      group.appendChild(list);
      container.appendChild(group);
    } else if (col.type === "numeric" && col.min !== null && col.max !== null) {
      group.innerHTML = `<div class="filter-label"><span>${col.name}</span><span>Range</span></div>`;
      const pair = document.createElement("div");
      pair.className = "range-pair";
      const minIn = document.createElement("input");
      minIn.type = "number";
      minIn.step = "any";
      minIn.placeholder = `Min (${col.min})`;
      const maxIn = document.createElement("input");
      maxIn.type = "number";
      maxIn.step = "any";
      maxIn.placeholder = `Max (${col.max})`;

      const onNumChange = () => {
        if (minIn.value !== "" || maxIn.value !== "") {
          state.filters.numeric[col.name] = { min: minIn.value, max: maxIn.value };
        } else {
          delete state.filters.numeric[col.name];
        }
        refreshAnalysis();
      };
      minIn.addEventListener("change", onNumChange);
      maxIn.addEventListener("change", onNumChange);
      pair.append(minIn, maxIn);
      group.appendChild(pair);
      container.appendChild(group);
    } else if (col.type === "datetime" && col.min_date && col.max_date) {
      group.innerHTML = `<div class="filter-label"><span>${col.name}</span><span>Date</span></div>`;
      const pair = document.createElement("div");
      pair.className = "range-pair";
      const sIn = document.createElement("input");
      sIn.type = "date";
      sIn.value = col.min_date;
      const eIn = document.createElement("input");
      eIn.type = "date";
      eIn.value = col.max_date;

      const onDateChange = () => {
        state.filters.dates[col.name] = { start: sIn.value, end: eIn.value };
        refreshAnalysis();
      };
      sIn.addEventListener("change", onDateChange);
      eIn.addEventListener("change", onDateChange);
      pair.append(sIn, eIn);
      group.appendChild(pair);
      container.appendChild(group);
    }
  });
}

/* -------------------- Render UI Sections -------------------- */
function renderCleaningBanner() {
  const autoItems = state.cleaningLog.filter((c) => c.applied_action !== "none" && c.applied_action !== "keep");
  const highItems = state.cleaningLog.filter((c) => c.tier === "high");
  const banner = $("cleaningBanner");

  if (!autoItems.length && !highItems.length) {
    banner.classList.add("hidden");
    return;
  }
  const parts = [];
  if (autoItems.length) {
    parts.push(
      "Auto-imputed: " +
        autoItems.map((c) => `${c.column} (${c.raw_nulls} nulls → ${c.applied_action}: ${c.fill_value})`).join(", ")
    );
  }
  if (highItems.length) {
    parts.push(`Flagged >50% missing: ${highItems.map((c) => c.column).join(", ")} (kept null)`);
  }
  $("cleaningBannerMsg").textContent = parts.join(" · ");
  banner.classList.remove("hidden");
}

function renderKPIs(kpis) {
  const grid = $("kpiGrid");
  grid.innerHTML = "";
  (kpis.cards || []).forEach((c) => {
    const div = document.createElement("div");
    div.className = "kpi-card";
    div.innerHTML = `
      <div class="label">${c.label}</div>
      <div class="value">${c.value}</div>
      <div class="delta delta-${c.delta_type}">${c.delta}</div>
    `;
    grid.appendChild(div);
  });
  $("rowBadge").textContent = kpis.row_count.toLocaleString();
}

function renderRecommendations(recs) {
  const wrap = $("recCards");
  wrap.innerHTML = "";
  (recs || []).forEach((r) => {
    const card = document.createElement("div");
    card.className = "rec-card";
    card.innerHTML = `<strong>${r.title}</strong><p>${r.reason}</p>`;
    card.addEventListener("click", () => {
      state.chart = { chart_type: r.chart_type, x: r.x, y: r.y || "", color: "", agg: r.agg };
      syncChartSelects();
      refreshAnalysis();
    });
    wrap.appendChild(card);
  });
}

function renderMainChart(payload) {
  const errEl = $("chartError");
  const reasonEl = $("chartReasoning");

  if (payload.error) {
    errEl.textContent = payload.error;
    errEl.classList.remove("hidden");
    reasonEl.textContent = "";
    Plotly.purge("plotlyChart");
    return;
  }
  errEl.classList.add("hidden");
  reasonEl.textContent = payload.reasoning || "";

  const theme = getPlotlyTheme();
  const layout = {
    title: { text: payload.title, font: { size: 15, color: theme.font.color } },
    paper_bgcolor: theme.paper_bgcolor,
    plot_bgcolor: theme.plot_bgcolor,
    font: theme.font,
    colorway: theme.colorway,
    margin: { t: 44, r: 20, b: 54, l: 58 },
    xaxis: { title: payload.x_label, gridcolor: theme.gridcolor, automargin: true },
    yaxis: { title: payload.y_label, gridcolor: theme.gridcolor, automargin: true },
    hovermode: "closest",
    legend: { orientation: "h", y: -0.2 },
  };

  Plotly.newPlot("plotlyChart", payload.traces, layout, { responsive: true, displaylogo: false });

  // Click-to-drill-down: clicking any bar, point, or donut slice filters the dashboard
  const chartDiv = $("plotlyChart");
  chartDiv.removeAllListeners && chartDiv.removeAllListeners("plotly_click");
  chartDiv.on("plotly_click", (evt) => {
    if (!evt.points || !evt.points.length) return;
    const pt = evt.points[0];
    const clickedVal = pt.label !== undefined ? pt.label : pt.x;
    if (clickedVal !== undefined && state.chart.x) {
      state.drilldown = { column: state.chart.x, value: clickedVal };
      $("drilldownText").textContent = `${state.chart.x} = ${clickedVal}`;
      $("drilldownPill").classList.remove("hidden");
      refreshAnalysis();
      toast(`Filtered to ${state.chart.x} = ${clickedVal}`);
    }
  });
}

function renderInsights(insights) {
  const list = $("insightsList");
  list.innerHTML = "";
  (insights || []).forEach((item) => {
    const div = document.createElement("div");
    div.className = "insight-item";
    div.innerHTML = `<strong>${item.title}</strong><p>${item.text}</p>`;
    list.appendChild(div);
  });
}

function renderSandbox(sc, log) {
  $("gradePill").textContent = sc.grade;
  $("scoreGrade").textContent = sc.grade;
  $("scoreNum").textContent = `${sc.score}/100`;

  const ringColor = sc.score >= 85 ? "var(--success)" : sc.score >= 70 ? "var(--warning)" : "var(--danger)";
  $("scoreRing").style.borderColor = ringColor;

  $("scoreStats").innerHTML = `
    <span>Raw Completeness: <strong>${sc.raw_completeness}%</strong></span>
    <span>After Cleaning: <strong>${sc.cleaned_completeness}%</strong></span>
    <span>Duplicates: <strong>${sc.duplicate_rows}</strong></span>
  `;
  $("dupCountLabel").textContent = sc.duplicate_rows;
  $("toggleDropDuplicates").checked = state.dropDuplicates;

  const tbody = $("cleaningTableBody");
  tbody.innerHTML = "";
  log.forEach((item) => {
    const tr = document.createElement("tr");
    // Offer only strategies that make sense for each column's data type
    const opts =
      item.type === "numeric"
        ? ["auto", "keep", "drop", "mean", "median", "zero", "ffill"]
        : item.type === "categorical"
        ? ["auto", "keep", "drop", "mode", "unknown", "ffill"]
        : ["auto", "keep", "drop", "ffill"];

    const selHtml = opts
      .map((o) => `<option value="${o}" ${item.selected_mode === o ? "selected" : ""}>${o.toUpperCase()}</option>`)
      .join("");

    tr.innerHTML = `
      <td><strong>${item.column}</strong></td>
      <td>${item.type}</td>
      <td class="mono">${item.raw_nulls} (${item.raw_null_pct}%)</td>
      <td><span class="tier-badge tier-${item.tier}">${item.tier}</span></td>
      <td>
        ${
          item.raw_nulls === 0
            ? `<span class="muted">Clean</span>`
            : `<select class="clean-override" data-col="${item.column}">${selHtml}</select>`
        }
      </td>
      <td>${item.fill_value ? `<code>${item.fill_value}</code>` : `<span class="muted">—</span>`}</td>
      <td style="white-space:normal;min-width:220px;">${item.reason}</td>
    `;
    tbody.appendChild(tr);
  });

  tbody.querySelectorAll(".clean-override").forEach((sel) => {
    sel.addEventListener("change", (e) => {
      state.overrides[e.target.dataset.col] = e.target.value;
      applyCleaningChanges();
    });
  });
}

function renderCorrelations(corr) {
  const pairsEl = $("corrPairs");
  if (!corr || !corr.columns || corr.columns.length < 2) {
    $("corrHeatmap").innerHTML = `<p class="muted" style="padding:20px;">Need at least 2 numeric columns to compute correlations.</p>`;
    pairsEl.innerHTML = "";
    return;
  }

  const theme = getPlotlyTheme();
  const trace = {
    type: "heatmap",
    z: corr.matrix,
    x: corr.columns,
    y: corr.columns,
    zmin: -1,
    zmax: 1,
    colorscale: "RdBu",
    reversescale: true,
    text: corr.matrix.map((row) => row.map((v) => v.toFixed(2))),
    texttemplate: "%{text}",
  };
  Plotly.newPlot(
    "corrHeatmap",
    [trace],
    {
      paper_bgcolor: theme.paper_bgcolor,
      plot_bgcolor: theme.plot_bgcolor,
      font: theme.font,
      margin: { t: 24, r: 24, b: 80, l: 100 },
    },
    { responsive: true, displaylogo: false }
  );

  pairsEl.innerHTML = "";
  (corr.pairs || []).forEach((p) => {
    const div = document.createElement("div");
    div.className = "corr-card";
    div.innerHTML = `<strong>${p.col1} &harr; ${p.col2} <span class="mono">(r = ${p.r >= 0 ? "+" : ""}${p.r})</span></strong><p>${p.summary}</p>`;
    pairsEl.appendChild(div);
  });
}

function renderPreviewTable(rows) {
  const thead = $("previewThead");
  const tbody = $("previewTbody");
  if (!rows || !rows.length) {
    thead.innerHTML = "";
    tbody.innerHTML = `<tr><td class="muted" style="padding:16px;">No matching rows.</td></tr>`;
    return;
  }

  const q = ($("tableSearch").value || "").trim().toLowerCase();
  const cols = Object.keys(rows[0]);
  thead.innerHTML = "<tr>" + cols.map((c) => `<th>${c}</th>`).join("") + "</tr>";

  const filtered = q
    ? rows.filter((r) => cols.some((c) => String(r[c] ?? "").toLowerCase().includes(q)))
    : rows;

  tbody.innerHTML = filtered
    .map(
      (r) =>
        "<tr>" +
        cols
          .map((c) => {
            const val = r[c];
            return val === "NULL" ? `<td><span class="null-pill">NULL</span></td>` : `<td>${val}</td>`;
          })
          .join("") +
        "</tr>"
    )
    .join("");
}

/* -------------------- Backend API Calls (Live Sync) -------------------- */
async function refreshAnalysis() {
  if (!state.sessionId) return;
  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        filters: state.filters,
        query_expr: state.queryExpr,
        drilldown: state.drilldown,
        chart: state.chart,
        metric_col: state.metricCol,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Analysis failed.");

    if (data.query_error) {
      $("queryError").textContent = data.query_error;
      $("queryError").classList.remove("hidden");
    } else {
      $("queryError").classList.add("hidden");
    }

    state.lastChartPayload = data.chart;
    state.correlations = data.correlations;
    state.previewRows = data.preview;

    renderKPIs(data.kpis);
    renderMainChart(data.chart);
    renderInsights(data.insights);
    renderPreviewTable(data.preview);
  } catch (err) {
    toast(err.message);
  }
}

async function applyCleaningChanges() {
  if (!state.sessionId) return;
  showLoader(true);
  try {
    const res = await fetch("/api/clean", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        overrides: state.overrides,
        drop_duplicates: state.dropDuplicates,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Cleaning update failed.");

    state.cleaningLog = data.cleaning_log;
    state.scorecard = data.scorecard;
    state.columns = data.columns;
    renderCleaningBanner();
    renderSandbox(data.scorecard, data.cleaning_log);
    await refreshAnalysis();
    toast("Cleaning rules updated");
  } catch (err) {
    toast(err.message);
  } finally {
    showLoader(false);
  }
}

// Generic file downloader for /api/export/csv and /api/export/report
async function exportFile(endpoint, filename) {
  if (!state.sessionId) return;
  try {
    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        filters: state.filters,
        query_expr: state.queryExpr,
        drilldown: state.drilldown,
      }),
    });
    if (!res.ok) throw new Error("Export failed.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    toast(`Downloaded ${filename}`);
  } catch (err) {
    toast(err.message);
  }
}
