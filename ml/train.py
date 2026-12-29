"""Train and evaluate Decision Tree, Random Forest and Logistic Regression."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from backend.config import DATASET_PATH, FEATURE_COLUMNS, MODELS_DIR, RANDOM_SEED, RESULTS_DIR, ensure_directories
from ml.features import features_to_frame

LABEL_MAP = {"EDGE": 0, "CLOUD": 1}
INV_LABEL = {0: "EDGE", 1: "CLOUD"}


def _models() -> dict[str, Any]:
    return {
        "decision_tree": DecisionTreeClassifier(
            max_depth=6,
            min_samples_leaf=6,
            class_weight="balanced",
            random_state=RANDOM_SEED,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=120,
            max_depth=8,
            min_samples_leaf=4,
            class_weight="balanced",
            random_state=RANDOM_SEED,
            n_jobs=1,
        ),
        "logistic_regression": Pipeline(
            steps=[
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=500,
                        class_weight="balanced",
                        random_state=RANDOM_SEED,
                    ),
                ),
            ]
        ),
    }


def _class_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, Any]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "precision_edge": round(float(precision_score(y_true, y_pred, pos_label=0, zero_division=0)), 4),
        "recall_edge": round(float(recall_score(y_true, y_pred, pos_label=0, zero_division=0)), 4),
        "f1_edge": round(float(f1_score(y_true, y_pred, pos_label=0, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
    }


def _feature_importance(name: str, model: Any) -> dict[str, float]:
    if name == "logistic_regression":
        coef = np.abs(model.named_steps["clf"].coef_[0])
        values = coef / (coef.sum() or 1.0)
    elif hasattr(model, "feature_importances_"):
        values = model.feature_importances_
    else:
        values = np.zeros(len(FEATURE_COLUMNS))
    pairs = sorted(zip(FEATURE_COLUMNS, values), key=lambda item: item[1], reverse=True)
    return {key: round(float(val), 5) for key, val in pairs}


def _plot_confusion(name: str, matrix: list[list[int]], path: Path) -> None:
    fig, ax = plt.subplots(figsize=(4.4, 3.8))
    array = np.array(matrix)
    ax.imshow(array, cmap="Greens")
    ax.set_xticks([0, 1], ["EDGE", "CLOUD"])
    ax.set_yticks([0, 1], ["EDGE", "CLOUD"])
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title(name.replace("_", " ").title())
    for i in range(array.shape[0]):
        for j in range(array.shape[1]):
            ax.text(j, i, str(array[i, j]), ha="center", va="center", color="black")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def _plot_importance(name: str, importance: dict[str, float], path: Path) -> None:
    labels = list(importance.keys())[::-1]
    values = list(importance.values())[::-1]
    fig, ax = plt.subplots(figsize=(7.4, 4.8))
    ax.barh(labels, values, color="#2f6f4e")
    ax.set_title(f"{name.replace('_', ' ').title()} feature importance")
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def load_dataset(path: Path | None = None) -> pd.DataFrame:
    dataset_path = path or DATASET_PATH
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found at {dataset_path}. Run scripts/generate_dataset.py first.")
    frame = pd.read_csv(dataset_path)
    frame = frame.dropna(subset=FEATURE_COLUMNS + ["label"])
    frame = frame[frame["label"].isin(["EDGE", "CLOUD"])]
    return frame


def feature_ranges(frame: pd.DataFrame) -> dict[str, dict[str, float]]:
    ranges = {}
    for column in FEATURE_COLUMNS:
        ranges[column] = {
            "min": round(float(frame[column].min()), 3),
            "max": round(float(frame[column].max()), 3),
        }
    return ranges


def train_and_evaluate(dataset_path: Path | None = None) -> dict[str, Any]:
    ensure_directories()
    frame = load_dataset(dataset_path)
    x = features_to_frame(frame)
    y = frame["label"].map(LABEL_MAP).to_numpy()

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=RANDOM_SEED,
        stratify=y if len(np.unique(y)) > 1 else None,
    )

    both_classes = len(np.unique(y)) > 1
    if not both_classes:
        only = frame["label"].iloc[0] if len(frame) else "none"
        raise RuntimeError(
            "Training refused: the placement dataset contains only one class "
            f"({only}, {len(frame)} rows). Both EDGE and CLOUD labels are required. "
            "Regenerate the dataset after checking the Edge slowdown, network presets and workload sizes."
        )
    report: dict[str, Any] = {
        "rows": int(len(frame)),
        "train_rows": int(len(x_train)),
        "test_rows": int(len(x_test)),
        "class_balance": {key: int(value) for key, value in frame["label"].value_counts().to_dict().items()},
        "feature_ranges": feature_ranges(frame),
        "positive_class": "CLOUD",
        "models": {},
        "split": "stratified 80/20 hold-out; model selection uses 5-fold CV F1 on the full labelled set",
    }
    if not both_classes:
        report["split"] = (
            "80/20 hold-out. The measured labels contain only one class, so the split is not stratified "
            "and model selection uses 5-fold CV accuracy."
        )
        report["single_class_note"] = (
            "Every labelled row is EDGE. Logistic Regression is not fitted because that solver needs two classes. "
            "CLOUD precision, recall and F1 are zero because the hold-out set has no CLOUD rows."
        )
    best_name = None
    best_score = -1.0

    for name, model in _models().items():
        if name == "logistic_regression" and not both_classes:
            report["models"][name] = {
                "trained": False,
                "reason": "Logistic Regression needs both EDGE and CLOUD labels. This measured dataset contains only EDGE.",
            }
            continue
        started = time.perf_counter()
        model.fit(x_train, y_train)
        train_ms = (time.perf_counter() - started) * 1000.0

        infer_started = time.perf_counter()
        y_pred = model.predict(x_test)
        infer_ms = ((time.perf_counter() - infer_started) * 1000.0) / max(len(x_test), 1)

        if both_classes:
            cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
            cv_scores = cross_val_score(model, x, y, cv=cv, scoring="f1")
            score_name = "cv_f1"
        else:
            cv = KFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
            cv_scores = cross_val_score(model, x, y, cv=cv, scoring="accuracy")
            score_name = "cv_accuracy"
        metrics = _class_metrics(y_test, y_pred)
        importance = _feature_importance(name, model)
        model_path = MODELS_DIR / f"{name}.joblib"
        joblib.dump(model, model_path)
        _plot_confusion(name, metrics["confusion_matrix"], RESULTS_DIR / f"{name}_confusion.png")
        _plot_importance(name, importance, RESULTS_DIR / f"{name}_importance.png")

        report["models"][name] = {
            **metrics,
            "trained": True,
            "cv_f1_mean": round(float(np.mean(cv_scores)), 4) if both_classes else None,
            "cv_f1_std": round(float(np.std(cv_scores)), 4) if both_classes else None,
            "cv_accuracy_mean": round(float(np.mean(cv_scores)), 4) if not both_classes else None,
            "cv_accuracy_std": round(float(np.std(cv_scores)), 4) if not both_classes else None,
            "train_ms": round(train_ms, 2),
            "predict_ms_per_sample": round(infer_ms, 4),
            "feature_importance": importance,
            "model_path": f"ml/models/{name}.joblib",
            "selection_score": score_name,
        }
        score = float(np.mean(cv_scores))
        if score > best_score:
            best_score = score
            best_name = name

    if best_name is None:
        raise RuntimeError("No placement model could be trained from the measured dataset.")

    # Refit the selected model on the training split only. The hold-out rows stay unseen.
    selected = _models()[best_name]
    selected.fit(x_train, y_train)
    joblib.dump(selected, MODELS_DIR / "best_model.joblib")
    report["selected_model"] = best_name
    report["selected_by"] = (
        "highest mean 5-fold CV F1 for the CLOUD class"
        if both_classes
        else "highest mean 5-fold CV accuracy, because the measured labels contain only one class"
    )
    (MODELS_DIR / "metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (RESULTS_DIR / "model_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (MODELS_DIR / "feature_ranges.json").write_text(json.dumps(report["feature_ranges"], indent=2), encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Train placement classifiers")
    parser.add_argument("--dataset", type=Path, default=DATASET_PATH)
    args = parser.parse_args()
    report = train_and_evaluate(args.dataset)
    print(json.dumps({k: report[k] for k in ("rows", "class_balance", "selected_model")}, indent=2))
    for name, metrics in report["models"].items():
        if not metrics.get("trained", True):
            print(f"{name}: not trained ({metrics.get('reason')})")
            continue
        print(
            f"{name}: accuracy={metrics['accuracy']} precision={metrics['precision']} "
            f"recall={metrics['recall']} f1={metrics['f1']} cv_f1={metrics['cv_f1_mean']}"
        )


if __name__ == "__main__":
    main()
