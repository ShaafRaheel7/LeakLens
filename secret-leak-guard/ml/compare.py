import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.features import build_features

DATASET_PATH = PROJECT_ROOT / "data" / "generated" / "combined_dataset.csv"
OUTPUT_PATH = PROJECT_ROOT / "reports" / "compare.csv"

BASE_NUMERIC_COLUMNS = [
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

EXTRA_NUMERIC_COLUMNS = [
    "has_prefix_ghp",
    "has_prefix_akia",
    "has_prefix_sk",
    "has_prefix_eyj",
    "is_uuid",
    "is_hex_digest",
    "is_env_var_ref",
]

UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)
HEX_DIGEST_RE = re.compile(
    r"^(?:[0-9a-f]{32}|[0-9a-f]{40}|[0-9a-f]{64}|[0-9a-f]{128})$",
    re.IGNORECASE,
)
ENV_VAR_REF_RE = re.compile(
    r"(?:^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?$|process\.env\.|os\.environ|os\.getenv)",
    re.IGNORECASE,
)
KNOWN_TOKEN_RE = re.compile(
    r"(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,}|eyJ[A-Za-z0-9_-]{10,}\.|"
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"
)


def add_extra_features(df, base_X):
    """Add prefix, UUID, hex digest, and env-var reference features without modifying ml/features.py."""
    X = base_X.copy()
    values = df["value"].fillna("").astype(str)
    contexts = df["context"].fillna("").astype(str)

    X["has_prefix_ghp"] = values.str.startswith("ghp_").astype(int)
    X["has_prefix_akia"] = values.str.startswith("AKIA").astype(int)
    X["has_prefix_sk"] = values.str.startswith("sk-").astype(int)
    X["has_prefix_eyj"] = values.str.startswith("eyJ").astype(int)
    X["is_uuid"] = values.apply(lambda v: int(bool(UUID_RE.match(v.strip()))))
    X["is_hex_digest"] = values.apply(lambda v: int(bool(HEX_DIGEST_RE.match(v.strip()))))
    X["is_env_var_ref"] = [
        int(bool(ENV_VAR_REF_RE.search(v) or ENV_VAR_REF_RE.search(c)))
        for v, c in zip(values, contexts)
    ]
    return X


def patterns_only_predict(df, X):
    """Deterministic pattern-only baseline without ML."""
    values = df["value"].fillna("").astype(str)
    preds = []
    for val, is_ph, sec_var, ent, length in zip(
        values,
        X["is_placeholder"],
        X["secret_variable_name"],
        X["entropy"],
        X["value_length"],
    ):
        known = bool(KNOWN_TOKEN_RE.search(val))
        heuristic = bool(sec_var == 1 and is_ph == 0 and length >= 8 and ent >= 3.0)
        preds.append(1 if (known or heuristic) else 0)
    return np.array(preds, dtype=int)


def make_pipeline(vectorizer, numeric_cols, classifier):
    """Build a preprocessing + classifier pipeline."""
    preprocessor = ColumnTransformer([
        ("text", vectorizer, "combined_text"),
        ("numeric", StandardScaler(), numeric_cols),
    ])
    return Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", classifier),
    ])


def compute_metrics(y_true, y_pred):
    """Compute accuracy, precision, recall, F1, and confusion matrix counts."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def evaluate_cv_patterns(df_train, X_train, y_train, groups_train, n_splits=5):
    """Evaluate patterns-only baseline on GroupKFold out-of-fold predictions."""
    gkf = GroupKFold(n_splits=n_splits)
    oof_preds = np.zeros(len(df_train), dtype=int)

    for _, val_idx in gkf.split(X_train, y_train, groups_train):
        oof_preds[val_idx] = patterns_only_predict(
            df_train.iloc[val_idx],
            X_train.iloc[val_idx],
        )

    return compute_metrics(y_train, oof_preds)


def evaluate_cv_model(X_train, y_train, groups_train, pipeline_factory, n_splits=5):
    """Evaluate an ML pipeline on GroupKFold out-of-fold predictions."""
    gkf = GroupKFold(n_splits=n_splits)
    oof_preds = np.zeros(len(X_train), dtype=int)

    for tr_idx, val_idx in gkf.split(X_train, y_train, groups_train):
        model = pipeline_factory()
        model.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx])
        oof_preds[val_idx] = model.predict(X_train.iloc[val_idx])

    return compute_metrics(y_train, oof_preds)


def tune_threshold(y_val, y_prob, min_recall=0.0):
    """Tune decision threshold on validation probabilities only."""
    best = None
    for thresh in np.arange(0.10, 0.91, 0.02):
        preds = (y_prob >= thresh).astype(int)
        metrics = compute_metrics(y_val, preds)
        metrics["threshold"] = round(float(thresh), 2)
        if metrics["recall"] >= min_recall:
            if best is None or metrics["f1"] > best["f1"]:
                best = metrics

    if best is None:
        for thresh in np.arange(0.10, 0.91, 0.02):
            preds = (y_prob >= thresh).astype(int)
            metrics = compute_metrics(y_val, preds)
            metrics["threshold"] = round(float(thresh), 2)
            if best is None or metrics["f1"] > best["f1"]:
                best = metrics

    return best


def main():
    df = pd.read_csv(DATASET_PATH)
    base_X = build_features(df)
    full_X = add_extra_features(df, base_X)
    y = df["label"]
    groups = df["group_id"]

    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, val_idx = next(splitter.split(full_X, y, groups))

    df_train = df.iloc[train_idx].reset_index(drop=True)
    X_train = full_X.iloc[train_idx].reset_index(drop=True)
    y_train = y.iloc[train_idx].reset_index(drop=True)
    groups_train = groups.iloc[train_idx].reset_index(drop=True)

    X_val = full_X.iloc[val_idx].reset_index(drop=True)
    y_val = y.iloc[val_idx].reset_index(drop=True)

    word_tfidf = lambda: TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=5000,
        sublinear_tf=True,
    )
    char_tfidf = lambda: TfidfVectorizer(
        analyzer="char",
        ngram_range=(3, 5),
        max_features=5000,
        sublinear_tf=True,
    )

    all_numeric = BASE_NUMERIC_COLUMNS + EXTRA_NUMERIC_COLUMNS

    runs = [
        (
            "patterns-only",
            "Deterministic regex + heuristic baseline (no ML)",
            None,
        ),
        (
            "logreg-word",
            "Baseline ML: word TF-IDF (1-2) + base numeric + LogisticRegression",
            lambda: make_pipeline(
                word_tfidf(),
                BASE_NUMERIC_COLUMNS,
                LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
            ),
        ),
        (
            "rf-word",
            "Change classifier to RandomForest (word TF-IDF + base numeric)",
            lambda: make_pipeline(
                word_tfidf(),
                BASE_NUMERIC_COLUMNS,
                RandomForestClassifier(
                    n_estimators=100,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ),
        (
            "gb-word",
            "Change classifier to GradientBoosting (word TF-IDF + base numeric)",
            lambda: make_pipeline(
                word_tfidf(),
                BASE_NUMERIC_COLUMNS,
                GradientBoostingClassifier(
                    n_estimators=100,
                    max_features="sqrt",
                    random_state=42,
                ),
            ),
        ),
        (
            "logreg-char",
            "Change TF-IDF to char n-grams (3-5) with LogisticRegression",
            lambda: make_pipeline(
                char_tfidf(),
                BASE_NUMERIC_COLUMNS,
                LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
            ),
        ),
        (
            "logreg-char-extra",
            "Add prefix/UUID/hex/env-var features with char TF-IDF + LogisticRegression",
            lambda: make_pipeline(
                char_tfidf(),
                all_numeric,
                LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
            ),
        ),
        (
            "rf-char-extra",
            "Change classifier to RandomForest (char TF-IDF + extra features)",
            lambda: make_pipeline(
                char_tfidf(),
                all_numeric,
                RandomForestClassifier(
                    n_estimators=100,
                    class_weight="balanced",
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ),
        (
            "gb-char-extra",
            "Change classifier to GradientBoosting (char TF-IDF + extra features)",
            lambda: make_pipeline(
                char_tfidf(),
                all_numeric,
                GradientBoostingClassifier(
                    n_estimators=100,
                    max_features="sqrt",
                    random_state=42,
                ),
            ),
        ),
    ]

    results = []
    factories = {}

    for run_name, change_desc, factory in runs:
        if factory is None:
            metrics = evaluate_cv_patterns(df_train, X_train, y_train, groups_train)
        else:
            metrics = evaluate_cv_model(X_train, y_train, groups_train, factory)
            factories[run_name] = factory

        row = {"run": run_name, "change": change_desc, **metrics}
        results.append(row)
        print(
            f"[{run_name}] F1={metrics['f1']:.4f} "
            f"Recall={metrics['recall']:.4f} "
            f"Precision={metrics['precision']:.4f} "
            f"Acc={metrics['accuracy']:.4f}",
            flush=True,
        )

    results_df = pd.DataFrame(results)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results_df.to_csv(OUTPUT_PATH, index=False)
    print(f"\nSaved CV comparison to {OUTPUT_PATH}")

    baseline_row = results_df[results_df["run"] == "logreg-word"].iloc[0]
    baseline_recall = baseline_row["recall"]

    ml_rows = results_df[results_df["run"] != "patterns-only"]
    eligible = ml_rows[ml_rows["recall"] >= baseline_recall]
    if eligible.empty:
        eligible = ml_rows

    chosen_row = eligible.sort_values(by="f1", ascending=False).iloc[0]
    chosen_name = chosen_row["run"]
    print(
        f"\nSelected model (max F1 with CV recall >= {baseline_recall:.4f}): "
        f"{chosen_name} (CV F1={chosen_row['f1']:.4f}, CV Recall={chosen_row['recall']:.4f})"
    )

    # Fit selected model on full training split and tune threshold on validation split only
    chosen_model = factories[chosen_name]()
    chosen_model.fit(X_train, y_train)
    val_probs = chosen_model.predict_proba(X_val)[:, 1]

    default_val = compute_metrics(y_val, (val_probs >= 0.50).astype(int))
    tuned_val = tune_threshold(y_val, val_probs, min_recall=baseline_recall)

    print(
        f"Validation @ 0.50: F1={default_val['f1']:.4f}, "
        f"Recall={default_val['recall']:.4f}, Precision={default_val['precision']:.4f}, "
        f"Acc={default_val['accuracy']:.4f}, CM=[[tn={default_val['tn']}, fp={default_val['fp']}], [fn={default_val['fn']}, tp={default_val['tp']}]]"
    )
    print(
        f"Validation @ {tuned_val['threshold']:.2f} (tuned): F1={tuned_val['f1']:.4f}, "
        f"Recall={tuned_val['recall']:.4f}, Precision={tuned_val['precision']:.4f}, "
        f"Acc={tuned_val['accuracy']:.4f}, CM=[[tn={tuned_val['tn']}, fp={tuned_val['fp']}], [fn={tuned_val['fn']}, tp={tuned_val['tp']}]]"
    )


if __name__ == "__main__":
    main()
