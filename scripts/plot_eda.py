"""Write exploratory plots for the labelled placement dataset."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import DATASET_PATH, FEATURE_COLUMNS, RESULTS_DIR, ensure_directories


def plot_eda(dataset_path: Path | None = None) -> None:
    ensure_directories()
    frame = pd.read_csv(dataset_path or DATASET_PATH)
    counts = frame["label"].value_counts()
    fig, ax = plt.subplots(figsize=(4.8, 3.6))
    ax.bar(counts.index.astype(str), counts.values, color=["#2f6f4e", "#2d5f8a"][: len(counts)])
    ax.set_title("Placement class balance")
    ax.set_ylabel("Rows")
    for index, value in enumerate(counts.values):
        ax.text(index, value, str(int(value)), ha="center", va="bottom")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "eda_class_balance.png", dpi=140)
    plt.close(fig)

    columns = [name for name in FEATURE_COLUMNS if name in frame.columns]
    fig, axes = plt.subplots(4, 4, figsize=(11.2, 8.4))
    for axis, column in zip(axes.ravel(), columns):
        for label, color in (("EDGE", "#2f6f4e"), ("CLOUD", "#2d5f8a")):
            subset = frame.loc[frame["label"] == label, column]
            if len(subset):
                axis.hist(subset, bins=16, alpha=0.55, label=label, color=color)
        axis.set_title(column, fontsize=8)
        axis.tick_params(labelsize=7)
    for axis in axes.ravel()[len(columns) :]:
        axis.axis("off")
    handles, labels = axes.ravel()[0].get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, loc="upper right")
    fig.suptitle("Feature distributions by measured label")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "eda_feature_distributions.png", dpi=140)
    plt.close(fig)


def main() -> None:
    plot_eda()
    print(f"Wrote EDA plots under {RESULTS_DIR}")


if __name__ == "__main__":
    main()
