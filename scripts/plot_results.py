"""Write comparison graphs for the four placement strategies."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from backend.config import RESULTS_DIR

LABELS = {
    "ml_based": "ML-based",
    "rule_based": "Rule-based",
    "cloud_only": "Cloud-only",
    "edge_only": "Edge-only",
}
COLORS = {
    "ml_based": "#2f6f4e",
    "rule_based": "#c9842a",
    "cloud_only": "#2d5f8a",
    "edge_only": "#6b8f71",
}
ORDER = ["ml_based", "rule_based", "cloud_only", "edge_only"]


def _bars(frame: pd.DataFrame, column: str, title: str, ylabel: str, path: Path, scale: float = 1.0) -> None:
    ordered = frame.set_index("strategy").reindex(ORDER).reset_index()
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    labels = [LABELS.get(name, name) for name in ordered["strategy"]]
    values = [float(value) * scale for value in ordered[column].fillna(0)]
    colors = [COLORS.get(name, "#2f6f4e") for name in ordered["strategy"]]
    ax.bar(labels, values, color=colors)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def plot_strategy_comparison(strategy_summary: pd.DataFrame, scenario_summary: pd.DataFrame | None = None) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    _bars(strategy_summary, "avg_completion_ms", "Average completion time", "ms", RESULTS_DIR / "strategy_completion.png")
    _bars(strategy_summary, "avg_processing_ms", "Average processing time", "ms", RESULTS_DIR / "strategy_processing.png")
    _bars(
        strategy_summary,
        "avg_transfer_bytes",
        "Average network data transfer",
        "KB",
        RESULTS_DIR / "strategy_transfer.png",
        scale=1 / 1024,
    )
    _bars(
        strategy_summary,
        "decision_accuracy",
        "Decision accuracy against measured ground truth",
        "percent",
        RESULTS_DIR / "strategy_accuracy.png",
        scale=100,
    )
    if "avg_edge_cpu" in strategy_summary.columns:
        _bars(strategy_summary, "avg_edge_cpu", "Average Edge CPU during decisions", "percent", RESULTS_DIR / "strategy_edge_cpu.png")
        _bars(strategy_summary, "avg_cloud_cpu", "Average Cloud CPU during decisions", "percent", RESULTS_DIR / "strategy_cloud_cpu.png")

    if scenario_summary is None or scenario_summary.empty:
        return
    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    scenarios = list(dict.fromkeys(scenario_summary["scenario"].tolist()))
    width = 0.18
    for index, strategy in enumerate(ORDER):
        values = []
        for scenario in scenarios:
            match = scenario_summary[(scenario_summary["scenario"] == scenario) & (scenario_summary["strategy"] == strategy)]
            values.append(float(match["avg_completion_ms"].iloc[0]) if len(match) else 0.0)
        positions = [item + (index - 1.5) * width for item in range(len(scenarios))]
        ax.bar(positions, values, width=width, label=LABELS[strategy], color=COLORS[strategy])
    ax.set_xticks(range(len(scenarios)), scenarios, rotation=15)
    ax.set_ylabel("ms")
    ax.set_title("Completion time by scenario")
    ax.legend()
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "strategy_completion_by_scenario.png", dpi=140)
    plt.close(fig)


def main() -> None:
    overall = pd.read_csv(RESULTS_DIR / "strategy_comparison_overall.csv")
    scenario_path = RESULTS_DIR / "strategy_comparison.csv"
    scenario = pd.read_csv(scenario_path) if scenario_path.exists() else None
    plot_strategy_comparison(overall, scenario)
    print(f"Wrote graphs to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
