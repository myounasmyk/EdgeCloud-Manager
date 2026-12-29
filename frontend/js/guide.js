// Lightweight operator demo. Each step reports the live result, not a scripted outcome.
(function () {
  const demo = { index: 0, running: false, completed: false, lastSummary: "" };

  function el(id) {
    return document.getElementById(id);
  }

  function strategyLabel(strategy) {
    return (typeof STRATEGY_LABELS !== "undefined" && STRATEGY_LABELS[strategy]) || strategy;
  }

  async function setNetwork(preset) {
    await api("/api/network", { method: "POST", body: JSON.stringify({ preset }) });
    el("network-preset").value = preset;
    await refresh();
  }

  async function setConfirmation(enabled) {
    el("require-confirmation").checked = enabled;
    await api("/api/strategy", {
      method: "POST",
      body: JSON.stringify({
        strategy: el("strategy").value,
        require_confirmation: enabled,
      }),
    });
  }

  const STEPS = [
    {
      title: "Check that Edge and Cloud are linked",
      intro: "This step only reads the live status. It shows whether the Edge node can reach the Cloud worker right now.",
      run: async () => {
        const status = await api("/api/status");
        const delay = status.network.latency_ms == null ? "not available" : `${Number(status.network.latency_ms).toFixed(1)} ms`;
        if (status.network.connectivity) {
          return `Both services answered. Edge and Cloud are linked. Current latency is ${delay}. Edge CPU ${Number(status.edge.cpu).toFixed(1)}%, Cloud CPU ${Number(status.cloud.cpu).toFixed(1)}%.`;
        }
        return `The Cloud worker did not answer. Latency is ${delay}. Workloads can still run on the Edge node.`;
      },
    },
    {
      title: "Run a W2 irrigation alert",
      intro: "This sends a small urgent soil-moisture workload with the ML-based strategy. The explanation uses the real reading and the real placement.",
      run: async () => {
        await setNetwork("normal");
        await applyStrategy("ml_based");
        await applyPreset("W2", "small", "high");
        await setConfirmation(false);
        const result = await submitWorkload({ confirm: false });
        if (!result) return "The irrigation alert could not be started.";
        const output = result.execution && result.execution.result;
        const moisture = output && output.mean_moisture_m3m3 != null ? Number(output.mean_moisture_m3m3).toFixed(3) : "not available";
        const irrigate = output ? (output.irrigate ? "Irrigation was advised." : "Irrigation was not advised.") : "No soil result was returned.";
        const ran = result.execution ? result.execution.location : "nowhere yet";
        const time = result.execution ? `${result.execution.completion_ms} ms` : "not run";
        return `The system recommended ${result.recommendation.location} and the job ran on ${ran} in ${time}. Mean moisture ${moisture}. ${irrigate} Reason: ${result.recommendation.explanation}`;
      },
    },
    {
      title: "Run a W4 leaf check",
      intro: "This sends a real PlantVillage leaf. The result is the model prediction for that leaf.",
      run: async () => {
        await applyStrategy("ml_based");
        await applyPreset("W4", "medium", "medium");
        const result = await submitWorkload({ confirm: false });
        if (!result) return "The leaf check could not be started.";
        const output = result.execution && result.execution.result;
        const prediction = output ? output.prediction : "unknown";
        const confidence = output && output.confidence != null ? Number(output.confidence).toFixed(2) : "n/a";
        const ran = result.execution ? result.execution.location : "nowhere yet";
        return `The leaf check ran on ${ran}. The model predicted ${prediction} with confidence ${confidence}. Placement reason: ${result.recommendation.explanation}`;
      },
    },
    {
      title: "Compare the four strategies",
      intro: "This asks every strategy about the same live features. No workload is executed.",
      run: async () => {
        await applyPreset("W2", "small", "high");
        const rows = await compareStrategies();
        if (!rows || !rows.length) return "The comparison did not return any answers.";
        return rows.map((row) => `${strategyLabel(row.strategy)} recommended ${row.location}.`).join(" ");
      },
    },
    {
      title: "Poor rural link with a large W6 job",
      intro: "This switches the network preset to Poor rural link and compares the four strategies for a large UAV job.",
      run: async () => {
        await setNetwork("poor");
        await applyPreset("W6", "large", "low");
        const status = await api("/api/status");
        const rows = await compareStrategies();
        const delay = status.network.latency_ms == null ? "not available" : `${Number(status.network.latency_ms).toFixed(1)} ms`;
        const answers = (rows || []).map((row) => `${strategyLabel(row.strategy)} recommended ${row.location}`).join("; ");
        return `The poor rural link is now active. Measured latency is ${delay}. ${answers}.`;
      },
    },
    {
      title: "Keep the operator in control",
      intro: "This turns on Require confirmation before dispatch, submits a W1 weather job, and waits.",
      run: async () => {
        await setNetwork("normal");
        await applyStrategy("ml_based");
        await applyPreset("W1", "small", "medium");
        await setConfirmation(true);
        const result = await submitWorkload({ confirm: true });
        if (!result) return "The weather job could not be submitted.";
        if (result.pending_confirmation) {
          return `The system recommended ${result.recommendation.location} and then waited. The job has not run yet. Confirm or override from the recommendation card.`;
        }
        const ran = result.execution ? result.execution.location : "nowhere";
        return `Confirmation was requested, but the job ran immediately on ${ran}.`;
      },
    },
    {
      title: "Show the saved experiment charts",
      intro: "This reads the saved strategy comparison. The numbers come from the recorded experiment files.",
      run: async () => {
        await setConfirmation(false);
        await refresh();
        const history = await api("/api/history");
        const comparison = history.strategy_comparison || [];
        if (!comparison.length) {
          return "No saved strategy comparison is loaded yet, so the charts stay empty.";
        }
        const bits = comparison.map((item) => {
          const name = strategyLabel(item.strategy);
          return `${name}: average completion ${Number(item.avg_completion_ms || 0).toFixed(1)} ms`;
        });
        return `Saved experiment averages: ${bits.join("; ")}.`;
      },
    },
  ];

  function renderStep() {
    const step = STEPS[demo.index];
    el("demo-panel").classList.remove("hidden");
    el("demo-title").textContent = step.title;
    el("demo-progress").textContent = `Step ${demo.index + 1} of ${STEPS.length}`;
    el("demo-intro").textContent = step.intro;
    el("demo-result").textContent = demo.lastSummary || "Press Run this step. The explanation will describe what actually happened.";
    el("demo-back-btn").disabled = demo.index === 0 || demo.running;
    if (demo.completed && demo.index === STEPS.length - 1) el("demo-next-btn").textContent = "Finish demo";
    else if (demo.completed) el("demo-next-btn").textContent = "Next step";
    else el("demo-next-btn").textContent = "Run this step";
  }

  function startDemo() {
    demo.index = 0;
    demo.completed = false;
    demo.lastSummary = "";
    renderStep();
    el("demo-panel").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function runCurrentStep() {
    if (demo.running) return;
    demo.running = true;
    el("demo-next-btn").disabled = true;
    el("demo-result").textContent = "Running this step and reading the live result…";
    try {
      demo.lastSummary = await STEPS[demo.index].run();
      demo.completed = true;
      el("demo-result").textContent = demo.lastSummary;
      if (demo.index === STEPS.length - 1) {
        el("demo-next-btn").textContent = "Finish demo";
        el("demo-progress").textContent = `Finished ${STEPS.length} of ${STEPS.length}`;
      } else {
        el("demo-next-btn").textContent = "Next step";
      }
    } catch (err) {
      el("demo-result").textContent = `This step could not finish: ${err.message}`;
    } finally {
      demo.running = false;
      el("demo-next-btn").disabled = false;
      el("demo-back-btn").disabled = demo.index === 0;
    }
  }

  function bind() {
    if (!el("start-demo-btn")) return;
    el("start-demo-btn").addEventListener("click", () => startDemo());
    el("demo-close-btn").addEventListener("click", () => el("demo-panel").classList.add("hidden"));
    el("demo-back-btn").addEventListener("click", () => {
      if (demo.index === 0) return;
      demo.index -= 1;
      demo.completed = false;
      demo.lastSummary = "";
      renderStep();
    });
    el("demo-next-btn").addEventListener("click", () => {
      if (el("demo-next-btn").textContent === "Finish demo") {
        el("demo-panel").classList.add("hidden");
        return;
      }
      if (demo.completed && demo.index < STEPS.length - 1) {
        demo.index += 1;
        demo.completed = false;
        demo.lastSummary = "";
        renderStep();
        return;
      }
      runCurrentStep();
    });
  }

  window.EdgeCloudGuide = {
    onDashboardReady() {},
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bind);
  else bind();
})();
