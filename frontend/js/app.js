const STRATEGY_LABELS = {
  ml_based: "ML-based",
  rule_based: "Rule-based",
  cloud_only: "Cloud-only",
  edge_only: "Edge-only",
};
const STRATEGY_ORDER = ["ml_based", "rule_based", "cloud_only", "edge_only"];
const STRATEGY_COLORS = {
  ml_based: "#2f6f4e",
  rule_based: "#c9842a",
  cloud_only: "#2d5f8a",
  edge_only: "#6b8f71",
};

const state = {
  resourceChart: null,
  placementChart: null,
  latencyChart: null,
  processingChart: null,
  transferChart: null,
  accuracyChart: null,
  cpuChart: null,
  busy: false,
  uploadId: null,
  previewUrl: null,
};

const $ = (id) => document.getElementById(id);

function pct(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "--%";
  return `${Number(value).toFixed(1)}%`;
}

function setRing(id, value) {
  const amount = Math.max(0, Math.min(100, Number(value) || 0));
  $(id).style.setProperty("--p", amount);
}

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  const response = await fetch(path, {
    credentials: "same-origin",
    ...options,
    headers,
  });
  if (response.status === 401) {
    showLogin("Sign in to use the dashboard.");
    throw new Error("Authentication required");
  }
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return response.json();
}

function showLogin(message) {
  $("login-card").classList.remove("hidden");
  $("app").classList.add("hidden");
  if (message) $("login-message").textContent = message;
}

function showApp() {
  $("login-card").classList.add("hidden");
  $("app").classList.remove("hidden");
}

function fillSelect(select, items, valueKey = "id", labelKey = "label") {
  select.innerHTML = items
    .map((item) => {
      const value = typeof item === "string" ? item : item[valueKey];
      const label = typeof item === "string" ? item : item[labelKey];
      return `<option value="${value}">${label}</option>`;
    })
    .join("");
}

function setBusy(busy) {
  state.busy = busy;
  ["submit-btn", "decide-btn", "compare-btn", "sample-mix-btn", "preset-w2", "preset-w6", "upload-btn", "replay-btn"].forEach((id) => {
    if ($(id)) $(id).disabled = busy;
  });
}

function highlightStrategy(strategy) {
  document.querySelectorAll(".strategy-card").forEach((card) => {
    card.classList.toggle("active", card.dataset.strategy === strategy);
  });
}

async function applyStrategy(strategy) {
  $("strategy").value = strategy;
  highlightStrategy(strategy);
  await api("/api/strategy", {
    method: "POST",
    body: JSON.stringify({
      strategy,
      require_confirmation: $("require-confirmation").checked,
    }),
  });
  $("strategy-pill").textContent = `Strategy: ${STRATEGY_LABELS[strategy] || strategy}`;
}

function makeBarChart(canvasId, label, color) {
  return new Chart($(canvasId), {
    type: "bar",
    data: { labels: [], datasets: [{ label, data: [], backgroundColor: color }] },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true } },
    },
  });
}

function ensureCharts() {
  if (typeof Chart === "undefined") return;
  if (!state.resourceChart) {
    state.resourceChart = new Chart($("resource-chart"), {
      type: "line",
      data: {
        labels: [],
        datasets: [
          { label: "Edge CPU", data: [], borderColor: "#2f6f4e", tension: 0.3 },
          { label: "Cloud CPU", data: [], borderColor: "#2d5f8a", tension: 0.3 },
          { label: "Latency / 4", data: [], borderColor: "#c9842a", tension: 0.3 },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { position: "bottom" } },
        scales: {
          y: { beginAtZero: true },
          x: { ticks: { maxTicksLimit: 8, maxRotation: 0, autoSkip: true } },
        },
      },
    });
  }
  if (!state.placementChart) {
    state.placementChart = new Chart($("placement-chart"), {
      type: "doughnut",
      data: {
        labels: ["EDGE", "CLOUD"],
        datasets: [{ data: [0, 0], backgroundColor: ["#2f6f4e", "#2d5f8a"] }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });
  }
  if (!state.latencyChart) state.latencyChart = makeBarChart("compare-latency-chart", "ms", "#2f6f4e");
  if (!state.processingChart) state.processingChart = makeBarChart("compare-processing-chart", "ms", "#6b8f71");
  if (!state.transferChart) state.transferChart = makeBarChart("compare-transfer-chart", "KB", "#2d5f8a");
  if (!state.accuracyChart) state.accuracyChart = makeBarChart("compare-accuracy-chart", "%", "#c9842a");
  if (!state.cpuChart) state.cpuChart = makeBarChart("compare-cpu-chart", "%", "#1d4a33");
}

function renderStatus(status) {
  const pill = $("health-pill");
  pill.classList.remove("warn", "bad");
  if (status.network.connectivity) {
    pill.textContent = "Edge and Cloud linked";
  } else {
    pill.textContent = "Cloud unreachable";
    pill.classList.add("warn");
  }
  $("strategy-pill").textContent = `Strategy: ${STRATEGY_LABELS[status.strategy] || status.strategy}`;
  $("mode-pill").textContent = `Network ${status.network_mode || "--"} · metrics ${status.metrics_mode || "--"}`;
  $("edge-cpu").textContent = pct(status.edge.cpu);
  $("edge-ram").textContent = pct(status.edge.ram);
  $("cloud-cpu").textContent = pct(status.cloud.cpu);
  $("cloud-ram").textContent = pct(status.cloud.ram);
  setRing("edge-cpu-ring", status.edge.cpu);
  setRing("edge-ram-ring", status.edge.ram);
  setRing("cloud-cpu-ring", status.cloud.cpu);
  setRing("cloud-ram-ring", status.cloud.ram);
  $("edge-status").textContent = `Average CPU ${pct(status.edge.cpu_avg)} · RAM avg ${pct(status.edge.ram_avg)}`;
  $("cloud-status").textContent = status.cloud.error
    ? "Cloud metrics unavailable"
    : `Average CPU ${pct(status.cloud.cpu_avg)} · RAM avg ${pct(status.cloud.ram_avg)}`;
  $("net-latency").textContent = status.network.latency_ms == null ? "n/a" : `${Number(status.network.latency_ms).toFixed(1)} ms`;
  $("net-bw").textContent = `${Number(status.network.bandwidth_mbps ?? 0).toFixed(1)} Mbps`;
  $("net-rtt").textContent = status.network.measured_rtt_ms == null ? "n/a" : `${Number(status.network.measured_rtt_ms).toFixed(1)} ms`;
  $("net-link").textContent = status.network.connectivity ? "Connected" : "Disconnected";
  $("strategy").value = status.strategy;
  highlightStrategy(status.strategy);
  $("require-confirmation").checked = Boolean(status.require_confirmation);
  $("network-preset").value = status.network.emulation?.preset || "normal";
  renderPending(status.pending || []);
  renderModel(status.ml || {});
}

function renderPending(pending) {
  const box = $("pending-box");
  const signature = pending.map((item) => `${item.id}:${item.recommended}`).join("|");
  if (box.dataset.signature === signature) return;
  box.dataset.signature = signature;
  if (!pending.length) {
    box.classList.add("hidden");
    box.innerHTML = "";
    return;
  }
  box.classList.remove("hidden");
  box.innerHTML = pending
    .map(
      (item) => `
      <p><strong>Pending ${item.workload_type}</strong>: ${item.explanation}</p>
      <div class="actions">
        <button data-confirm="${item.id}" data-location="${item.recommended}">Confirm ${item.recommended}</button>
        <button data-confirm="${item.id}" data-location="EDGE">Override EDGE</button>
        <button data-confirm="${item.id}" data-location="CLOUD">Override CLOUD</button>
      </div>`
    )
    .join("");
}

function renderDecision(payload) {
  const rec = payload.recommendation;
  $("rec-location").textContent = `Recommended Location: ${rec.location}`;
  $("rec-location").classList.toggle("cloud", rec.location === "CLOUD");
  $("rec-explanation").textContent = rec.explanation;
  $("rec-confidence").textContent = rec.confidence == null ? "--" : rec.confidence;
  $("rec-overhead").textContent = payload.decision_overhead_ms == null ? "--" : `${payload.decision_overhead_ms} ms`;
  $("rec-executed").textContent = payload.execution ? payload.execution.location : "awaiting operator";
  $("rec-completion").textContent = payload.execution ? `${payload.execution.completion_ms} ms` : "--";
}

function renderDecisionCards(rows) {
  const recent = rows.slice(0, 3);
  $("decision-cards").innerHTML = recent.length
    ? recent
        .map((row) => {
          const location = row.executed || row.recommended;
          const tone = location === "CLOUD" ? "cloud" : "edge";
          return `<article class="decision-card">
            <span class="badge ${tone}">${location}</span>
            <strong>${row.workload_type} · ${STRATEGY_LABELS[row.strategy] || row.strategy}</strong>
            <p>${row.explanation || "No explanation recorded."}</p>
          </article>`;
        })
        .join("")
    : "";
}

function updateCompareChart(chart, labels, values, colors) {
  chart.data.labels = labels;
  chart.data.datasets[0].data = values;
  chart.data.datasets[0].backgroundColor = colors;
  chart.update("none");
}

function renderHistory(history) {
  const rows = history.decisions || [];
  renderDecisionCards(rows);
  $("decision-rows").innerHTML = rows.length
    ? rows
        .map(
          (row) => `<tr>
            <td>${(row.ts || "").replace("T", " ").slice(0, 19)}</td>
            <td>${row.workload_type} · ${row.size_class}</td>
            <td>${STRATEGY_LABELS[row.strategy] || row.strategy}</td>
            <td>${row.recommended}</td>
            <td>${row.executed || row.status}</td>
            <td>${row.explanation || ""}</td>
          </tr>`
        )
        .join("")
    : `<tr><td colspan="6">No decisions recorded yet.</td></tr>`;

  if (!state.resourceChart || !state.placementChart) return;

  const labels = (history.edge || []).map((item) => (item.ts || "").slice(11, 19));
  state.resourceChart.data.labels = labels;
  state.resourceChart.data.datasets[0].data = (history.edge || []).map((item) => item.cpu);
  state.resourceChart.data.datasets[1].data = (history.cloud || []).map((item) => item.cpu);
  state.resourceChart.data.datasets[2].data = (history.network || []).map((item) => (item.latency_ms || 0) / 4);
  state.resourceChart.update("none");

  const executions = history.executions || [];
  state.placementChart.data.datasets[0].data = [
    executions.filter((item) => item.location === "EDGE").length,
    executions.filter((item) => item.location === "CLOUD").length,
  ];
  state.placementChart.update("none");

  const comparison = history.strategy_comparison || [];
  if (comparison.length && state.latencyChart) {
    const ordered = STRATEGY_ORDER
      .map((key) => comparison.find((item) => item.strategy === key))
      .filter(Boolean);
    const labelsExp = ordered.map((item) => STRATEGY_LABELS[item.strategy] || item.strategy);
    const colors = ordered.map((item) => STRATEGY_COLORS[item.strategy] || "#2f6f4e");
    updateCompareChart(state.latencyChart, labelsExp, ordered.map((item) => Number(item.avg_completion_ms || 0).toFixed(1)), colors);
    updateCompareChart(state.processingChart, labelsExp, ordered.map((item) => Number(item.avg_processing_ms || 0).toFixed(1)), colors);
    updateCompareChart(state.transferChart, labelsExp, ordered.map((item) => (Number(item.avg_transfer_bytes || 0) / 1024).toFixed(1)), colors);
    updateCompareChart(state.accuracyChart, labelsExp, ordered.map((item) => (Number(item.decision_accuracy || 0) * 100).toFixed(1)), colors);
    updateCompareChart(state.cpuChart, labelsExp, ordered.map((item) => Number(item.avg_edge_cpu || 0).toFixed(1)), colors);
    $("compare-summary-rows").innerHTML = ordered
      .map(
        (item) => `<tr>
          <td>${STRATEGY_LABELS[item.strategy] || item.strategy}</td>
          <td>${item.runs}</td>
          <td>${Number(item.avg_completion_ms || 0).toFixed(1)}</td>
          <td>${Number(item.avg_processing_ms || 0).toFixed(1)}</td>
          <td>${(Number(item.avg_transfer_bytes || 0) / 1024).toFixed(1)}</td>
          <td>${Number(item.avg_edge_cpu || 0).toFixed(1)}</td>
          <td>${(Number(item.decision_accuracy || 0) * 100).toFixed(1)}%</td>
        </tr>`
      )
      .join("");
    $("compare-note").textContent = "Measured averages for ML-based, rule-based, Cloud-only and Edge-only placement.";
  }
}

function renderModel(metrics) {
  if (!metrics.models) {
    $("model-report").textContent = "Training metrics appear after the models are trained.";
    return;
  }
  const selected = metrics.selected_model;
  const note = metrics.single_class_note
    ? `<p class="muted">${metrics.single_class_note}</p>`
    : "";
  $("model-report").innerHTML = note + Object.entries(metrics.models)
    .map(([name, values]) => {
      const mark = name === selected ? " · selected" : "";
      if (values.trained === false) {
        return `<div class="metric-row"><span>${name.replaceAll("_", " ")}</span><strong>${values.reason}</strong></div>`;
      }
      return `<div class="metric-row"><span>${name.replaceAll("_", " ")}${mark}</span><strong>accuracy ${values.accuracy} · precision ${values.precision} · recall ${values.recall} · F1 ${values.f1}</strong></div>`;
    })
    .join("");
}

async function refresh() {
  const [status, history] = await Promise.all([api("/api/status"), api("/api/history")]);
  renderStatus(status);
  renderHistory(history);
}

function workloadPayload(extra = {}) {
  const sampleId = $("sample-id") && $("sample-id").value ? $("sample-id").value : null;
  return {
    workload_type: $("workload-type").value,
    size_class: $("size-class").value,
    urgency: $("urgency").value,
    strategy: $("strategy").value,
    confirm: $("require-confirmation").checked,
    sample_id: state.uploadId ? null : sampleId,
    upload_id: state.uploadId,
    ...extra,
  };
}

function showPreview(url) {
  state.previewUrl = url || null;
  ["sample-preview", "result-preview"].forEach((id) => {
    const image = $(id);
    if (!image) return;
    if (url) {
      image.src = url;
      image.classList.remove("hidden");
    } else {
      image.removeAttribute("src");
      image.classList.add("hidden");
    }
  });
}

function renderWorkloadOutput(result) {
  const workload = result.workload || {};
  const execution = result.execution || {};
  const output = execution.result || result.output || null;
  if (workload.preview_url) showPreview(workload.preview_url);
  if (!output) {
    $("workload-output").textContent = "Recommendation ready. Execute the workload to see the processed result.";
    return;
  }
  $("workload-output").textContent = JSON.stringify(
    {
      source: workload.source_label,
      dataset: workload.dataset_id,
      executed_on: execution.location,
      completion_ms: execution.completion_ms,
      result: output,
    },
    null,
    2
  );
}

async function loadDatasets() {
  const body = await api("/api/datasets");
  $("dataset-rows").innerHTML = body.datasets
    .map(
      (item) => `<tr>
        <td>${item.title}</td>
        <td>${(item.workload_types || []).join(", ") || "network scenarios"}</td>
        <td>${item.license}</td>
        <td>${item.available ? "shipped" : "missing"}</td>
      </tr>`
    )
    .join("");
}

async function loadSamples() {
  const type = $("workload-type").value;
  const body = await api(`/api/samples?workload_type=${encodeURIComponent(type)}`);
  const select = $("sample-id");
  select.innerHTML = body.samples
    .map((item) => `<option value="${item.id}">${item.label}</option>`)
    .join("");
  state.uploadId = null;
  const first = body.samples[0];
  $("sample-caption").textContent = first
    ? `${body.samples.length} real samples for ${type}.`
    : "No shipped samples for this workload.";
  showPreview(first && first.preview_url ? first.preview_url : null);
}

async function applyPreset(workloadType, sizeClass, urgency) {
  $("workload-type").value = workloadType;
  $("size-class").value = sizeClass;
  $("urgency").value = urgency;
  await loadSamples();
}

async function submitWorkload(extra = {}) {
  if (state.busy) return;
  setBusy(true);
  $("form-message").textContent = "Collecting features and placing workload…";
  try {
    const result = await api("/api/workloads", { method: "POST", body: JSON.stringify(workloadPayload(extra)) });
    renderDecision(result);
    renderWorkloadOutput(result);
    $("form-message").textContent = result.pending_confirmation
      ? "Recommendation ready. Confirm or override before execution."
      : `Executed on ${result.execution.location} in ${result.execution.completion_ms} ms.`;
    await refresh();
    return result;
  } finally {
    setBusy(false);
  }
}

async function recommendOnly() {
  if (state.busy) return;
  setBusy(true);
  $("form-message").textContent = "Collecting features and requesting a recommendation…";
  try {
    const result = await api("/api/decide", { method: "POST", body: JSON.stringify(workloadPayload()) });
    renderDecision({ recommendation: result.recommendation, decision_overhead_ms: null, execution: null });
    $("form-message").textContent = "Recommendation shown. Execution was not started.";
  } finally {
    setBusy(false);
  }
}

async function compareStrategies() {
  if (state.busy) return;
  setBusy(true);
  $("form-message").textContent = "Asking all four strategies for a recommendation…";
  try {
    const rows = [];
    for (const strategy of STRATEGY_ORDER) {
      const result = await api("/api/decide", {
        method: "POST",
        body: JSON.stringify(workloadPayload({ strategy })),
      });
      rows.push({
        strategy,
        location: result.recommendation.location,
        explanation: result.recommendation.explanation,
      });
    }
    $("compare-rows").innerHTML = rows
      .map(
        (row) => `<tr>
          <td>${STRATEGY_LABELS[row.strategy]}</td>
          <td>${row.location}</td>
          <td>${row.explanation}</td>
        </tr>`
      )
      .join("");
    $("form-message").textContent = "Four-strategy snapshot ready. No workload was executed.";
    return rows;
  } finally {
    setBusy(false);
  }
}

async function startDashboard() {
  showApp();
  ensureCharts();
  const meta = await api("/api/meta");
  fillSelect($("strategy"), meta.strategies);
  fillSelect($("workload-type"), meta.workload_types);
  fillSelect($("size-class"), meta.size_classes);
  fillSelect($("urgency"), meta.urgency_levels);
  $("strategy").value = meta.strategy;
  highlightStrategy(meta.strategy);
  $("require-confirmation").checked = meta.require_confirmation;
  await loadDatasets();
  await loadSamples();
  await refresh();
}

async function init() {
  $("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    $("login-message").textContent = "Checking token…";
    try {
      const response = await fetch("/api/login", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          token: $("token-input").value || null,
          username: $("username-input") ? $("username-input").value : null,
          password: $("password-input") ? $("password-input").value : null,
        }),
      });
      if (!response.ok) throw new Error("Invalid token");
      $("login-message").textContent = "";
      await startDashboard();
      if (window.EdgeCloudGuide) window.EdgeCloudGuide.onDashboardReady();
    } catch (err) {
      $("login-message").textContent = err.message;
    }
  });

  $("submit-btn").addEventListener("click", () => submitWorkload().catch((err) => {
    $("form-message").textContent = err.message;
    setBusy(false);
  }));
  $("decide-btn").addEventListener("click", () => recommendOnly().catch((err) => {
    $("form-message").textContent = err.message;
    setBusy(false);
  }));
  $("compare-btn").addEventListener("click", () => compareStrategies().catch((err) => {
    $("form-message").textContent = err.message;
    setBusy(false);
  }));
  $("sample-mix-btn").addEventListener("click", async () => {
    try {
      for (const type of ["W1", "W2", "W3", "W4", "W5", "W6"]) {
        $("workload-type").value = type;
        await loadSamples();
        await submitWorkload({ workload_type: type, sample_id: $("sample-id").value, upload_id: null });
      }
    } catch (err) {
      $("form-message").textContent = err.message;
      setBusy(false);
    }
  });
  $("preset-w2").addEventListener("click", () => applyPreset("W2", "small", "high").catch((err) => {
    $("form-message").textContent = err.message;
  }));
  $("preset-w6").addEventListener("click", () => applyPreset("W6", "large", "low").catch((err) => {
    $("form-message").textContent = err.message;
  }));
  $("workload-type").addEventListener("change", () => loadSamples().catch((err) => {
    $("dataset-message").textContent = err.message;
  }));
  $("sample-id").addEventListener("change", () => {
    const option = $("sample-id").selectedOptions[0];
    state.uploadId = null;
    const sample = option ? option.value : "";
    showPreview(sample.startsWith("leaf-") || sample.startsWith("disease-") || sample.startsWith("uav-")
      ? `/api/samples/${sample}/preview`
      : null);
    $("sample-caption").textContent = option ? option.textContent : "";
  });
  $("upload-btn").addEventListener("click", async () => {
    const file = $("upload-file").files[0];
    if (!file) {
      $("dataset-message").textContent = "Choose a CSV or image first.";
      return;
    }
    const form = new FormData();
    form.append("workload_type", $("workload-type").value);
    form.append("file", file);
    try {
      const uploaded = await api("/api/uploads", { method: "POST", body: form });
      state.uploadId = uploaded.upload_id;
      $("dataset-message").textContent = `Using upload ${uploaded.filename}.`;
      showPreview(uploaded.preview_url);
    } catch (err) {
      $("dataset-message").textContent = err.message;
    }
  });
  $("replay-btn").addEventListener("click", async () => {
    if (state.busy) return;
    setBusy(true);
    $("dataset-message").textContent = "Replaying real records…";
    try {
      const body = await api("/api/replay", {
        method: "POST",
        body: JSON.stringify({
          workload_type: $("workload-type").value,
          size_class: $("size-class").value,
          urgency: $("urgency").value,
          count: 4,
          strategy: $("strategy").value,
        }),
      });
      const last = body.runs[body.runs.length - 1];
      if (last) {
        renderDecision(last);
        renderWorkloadOutput(last);
      }
      $("dataset-message").textContent = `Replayed ${body.count} real ${$("workload-type").value} records.`;
      await refresh();
    } catch (err) {
      $("dataset-message").textContent = err.message;
    } finally {
      setBusy(false);
    }
  });
  $("refresh-btn").addEventListener("click", () => refresh().catch(console.error));
  if ($("operator-password-btn")) {
    $("operator-password-btn").addEventListener("click", async () => {
      const current = window.prompt("Current operator password");
      const next = window.prompt("New operator password, at least 8 characters");
      if (!current || !next) return;
      try {
        await api("/api/operator/password", {
          method: "POST",
          body: JSON.stringify({ current_password: current, new_password: next }),
        });
        window.alert("Password changed.");
      } catch (err) {
        window.alert(err.message);
      }
    });
  }
  $("strategy-cards").addEventListener("click", async (event) => {
    const card = event.target.closest(".strategy-card");
    if (!card) return;
    await applyStrategy(card.dataset.strategy);
  });
  $("strategy").addEventListener("change", async () => {
    await applyStrategy($("strategy").value);
  });
  $("require-confirmation").addEventListener("change", async () => {
    await api("/api/strategy", {
      method: "POST",
      body: JSON.stringify({
        strategy: $("strategy").value,
        require_confirmation: $("require-confirmation").checked,
      }),
    });
  });
  $("network-preset").addEventListener("change", async () => {
    await api("/api/network", { method: "POST", body: JSON.stringify({ preset: $("network-preset").value }) });
    await refresh();
  });
  $("pending-box").addEventListener("click", async (event) => {
    const button = event.target.closest("button[data-confirm]");
    if (!button) return;
    $("form-message").textContent = "Dispatching the confirmed workload…";
    try {
      const result = await api(`/api/decisions/${button.dataset.confirm}/confirm`, {
        method: "POST",
        body: JSON.stringify({ location: button.dataset.location }),
      });
      renderDecision({
        recommendation: {
          location: result.recommended,
          explanation: result.explanation,
          confidence: result.confidence,
        },
        execution: result.execution,
        decision_overhead_ms: result.decision_overhead_ms,
      });
      renderWorkloadOutput({ execution: result.execution, workload: result.workload || {} });
      const overrideNote = result.execution.location === result.recommended ? "" : " after an operator override";
      $("form-message").textContent = `Executed on ${result.execution.location} in ${result.execution.completion_ms} ms${overrideNote}.`;
      await refresh();
    } catch (err) {
      $("form-message").textContent = err.message;
    }
  });

  setInterval(() => {
    $("clock").textContent = new Date().toLocaleTimeString();
  }, 1000);

  const session = await fetch("/api/session", { credentials: "same-origin" }).then((response) => response.json());
  if (!session.authenticated || (session.role && session.role === "farmer")) {
    showLogin(session.role === "farmer" ? "This view is for operators. Open the farmer app instead." : "");
    return;
  }
  await startDashboard();
  if (window.EdgeCloudGuide) window.EdgeCloudGuide.onDashboardReady();
  setInterval(() => refresh().catch(() => {
    $("health-pill").textContent = "Edge service offline";
    $("health-pill").classList.add("bad");
  }), 4000);
}

init().catch((err) => {
  $("health-pill").textContent = "Dashboard failed to load";
  $("health-pill").classList.add("bad");
  console.error(err);
});
