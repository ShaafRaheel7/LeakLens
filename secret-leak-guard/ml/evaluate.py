import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.features import build_features

DATASET_PATH = PROJECT_ROOT / "data" / "generated" / "combined_dataset.csv"
OUTPUT_PATH = PROJECT_ROOT / "reports" / "experiments.csv"

SEEDS = [42, 43, 44, 45, 46]
SUBSETS = ["overall", "CredDetX", "synthetic"]

NUMERIC_COLUMNS = [
    "value_length",
    "entropy",
    "uppercase_ratio",
    "digit_ratio",
    "special_char_ratio",
    "is_placeholder",
    "secret_variable_name",
    "has_assignment",
    "placeholder_context",
]


def build_pipeline():
    """Build the same preprocessing and classifier pipeline as ml/train.py."""
    preprocessor = ColumnTransformer([
        (
            "text",
            TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=5000,
                sublinear_tf=True,
            ),
            "combined_text",
        ),
        (
            "numeric",
            StandardScaler(),
            NUMERIC_COLUMNS,
        ),
    ])

    return Pipeline([
        ("preprocessor", preprocessor),
        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=42,
            ),
        ),
    ])


def compute_subset_metrics(y_true, y_pred):
    """Compute classification metrics and confusion matrix counts for one subset."""
    tn, fp, fn, tp = confusion_matrix(
        y_true,
        y_pred,
        labels=[0, 1],
    ).ravel()

    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def evaluate_seeds(df, X, y, groups, seeds=SEEDS):
    """Run GroupShuffleSplit evaluation across multiple seeds."""
    per_subset = {subset: [] for subset in SUBSETS}

    for seed in seeds:
        splitter = GroupShuffleSplit(
            n_splits=1,
            test_size=0.2,
            random_state=seed,
        )
        train_idx, test_idx = next(splitter.split(X, y, groups))

        X_train = X.iloc[train_idx]
        X_test = X.iloc[test_idx]
        y_train = y.iloc[train_idx]
        y_test = y.iloc[test_idx]
        sources_test = df["source"].iloc[test_idx]

        model = build_pipeline()
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)

        per_subset["overall"].append(compute_subset_metrics(y_test, y_pred))

        for source_name in ("CredDetX", "synthetic"):
            mask = (sources_test == source_name).to_numpy()
            if mask.any():
                per_subset[source_name].append(
                    compute_subset_metrics(y_test.iloc[mask], y_pred[mask])
                )

    return per_subset


def summarize_results(per_subset, seeds=SEEDS, experiment="baseline"):
    """Aggregate mean and spread (std, min, max) across seeds."""
    rows = []
    metric_keys = ["accuracy", "precision", "recall", "f1", "tn", "fp", "fn", "tp"]

    for subset in SUBSETS:
        records = per_subset[subset]
        if not records:
            continue

        row = {
            "experiment": experiment,
            "subset": subset,
            "n_seeds": len(records),
            "seeds": ",".join(str(s) for s in seeds),
        }

        for key in metric_keys:
            values = np.array([r[key] for r in records], dtype=float)
            row[f"{key}_mean"] = round(float(np.mean(values)), 4)
            row[f"{key}_std"] = round(
                float(np.std(values, ddof=1)) if len(values) > 1 else 0.0, 4
            )
            row[f"{key}_min"] = round(float(np.min(values)), 4)
            row[f"{key}_max"] = round(float(np.max(values)), 4)

        rows.append(row)

    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(
        description="Evaluate the secret detection pipeline across 5 GroupShuffleSplit seeds."
    )
    parser.add_argument(
        "--experiment",
        default="baseline",
        help="Experiment name to log in reports/experiments.csv (default: baseline).",
    )
    args = parser.parse_args()

    df = pd.read_csv(DATASET_PATH)
    X = build_features(df)
    y = df["label"]
    groups = df["group_id"]

    per_subset = evaluate_seeds(df, X, y, groups, seeds=SEEDS)
    summary_df = summarize_results(per_subset, seeds=SEEDS, experiment=args.experiment)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    if OUTPUT_PATH.exists():
        existing_df = pd.read_csv(OUTPUT_PATH)
        if "experiment" in existing_df.columns:
            existing_df = existing_df[existing_df["experiment"] != args.experiment]
            combined_df = pd.concat([existing_df, summary_df], ignore_index=True)
        else:
            combined_df = summary_df
    else:
        combined_df = summary_df

    combined_df.to_csv(OUTPUT_PATH, index=False)

    print(f"Saved evaluation results to {OUTPUT_PATH}")
    print(summary_df.to_string(index=False))


if __name__ == "__main__":
    main()
