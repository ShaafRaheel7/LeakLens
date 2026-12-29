import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from datasets import load_dataset
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.features import build_features, normalize_file_extension
from scanner.scanner import extract_secrets_from_text

MODEL_PATH = PROJECT_ROOT / "models" / "secret_detector.joblib"
METRICS_PATH = PROJECT_ROOT / "models" / "model_metrics.json"
MODEL_VERSION = "1.0.0"
DEFAULT_THRESHOLD = 0.50


def spans_overlap(start_a, end_a, start_b, end_b):
    """Return True if two half-open character spans overlap."""
    return start_a < end_b and start_b < end_a


def match_findings_to_gold(findings, gold_spans):
    """Match findings 1-to-1 to gold spans by character overlap."""
    matched_gold = set()
    tp = 0

    for finding in findings:
        f_start = finding["start"]
        f_end = finding["end"]
        for idx, (g_start, g_end) in enumerate(gold_spans):
            if idx in matched_gold:
                continue
            if spans_overlap(f_start, f_end, g_start, g_end):
                matched_gold.add(idx)
                tp += 1
                break

    fp = len(findings) - tp
    fn = len(gold_spans) - tp
    return tp, fp, fn


def compute_prf(tp, fp, fn):
    """Compute precision, recall, and F1 from TP/FP/FN counts."""
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )
    return {
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "tp": int(tp),
        "fp": int(fp),
        "fn": int(fn),
    }


def evaluate_holdout():
    """Evaluate the saved scanner + model pipeline on CredDetX test split."""
    model = joblib.load(MODEL_PATH)

    if METRICS_PATH.exists():
        with open(METRICS_PATH, "r", encoding="utf-8") as file:
            metrics_data = json.load(file)
    else:
        metrics_data = {}

    threshold = float(metrics_data.get("threshold", DEFAULT_THRESHOLD))

    print("Loading CredDetX test split...")
    dataset = load_dataset("CobuildX-AI/CredDetX", split="test")
    print(f"Loaded {len(dataset)} test documents.")

    all_candidates = []
    doc_gold_spans = []
    doc_candidate_slices = []
    total_gold_spans = 0

    for doc_idx, document in enumerate(dataset):
        text = document["text"]
        metadata = document.get("meta") or {}
        ext = normalize_file_extension(metadata.get("file_type", "unknown"))
        virtual_path = ".env" if ext == ".env" else f"doc{ext}"

        gold_spans = [(s["start"], s["end"]) for s in document.get("spans", [])]
        doc_gold_spans.append(gold_spans)
        total_gold_spans += len(gold_spans)

        candidates = extract_secrets_from_text(text, virtual_path)
        start_idx = len(all_candidates)
        for cand in candidates:
            cand["_doc_idx"] = doc_idx
            cand["_overlaps_gold"] = int(
                any(
                    spans_overlap(cand["start"], cand["end"], gs, ge)
                    for gs, ge in gold_spans
                )
            )
            all_candidates.append(cand)
        end_idx = len(all_candidates)
        doc_candidate_slices.append((start_idx, end_idx))

    print(
        f"Extracted {len(all_candidates)} candidates across "
        f"{len(dataset)} documents ({total_gold_spans} gold spans)."
    )

    if all_candidates:
        cand_df = pd.DataFrame(all_candidates)
        features = build_features(cand_df)
        probabilities = model.predict_proba(features)[:, 1]
        predictions = (probabilities >= threshold).astype(int)
    else:
        predictions = []

    e2e_tp = 0
    e2e_fp = 0
    e2e_fn = 0
    extractor_tp = 0
    extractor_fp = 0
    extractor_fn = 0

    for doc_idx, (start_idx, end_idx) in enumerate(doc_candidate_slices):
        gold_spans = doc_gold_spans[doc_idx]
        doc_cands = all_candidates[start_idx:end_idx]
        doc_preds = predictions[start_idx:end_idx]

        etp, efp, efn = match_findings_to_gold(doc_cands, gold_spans)
        extractor_tp += etp
        extractor_fp += efp
        extractor_fn += efn

        positive_findings = [
            cand for cand, pred in zip(doc_cands, doc_preds) if pred == 1
        ]
        tp, fp, fn = match_findings_to_gold(positive_findings, gold_spans)
        e2e_tp += tp
        e2e_fp += fp
        e2e_fn += fn

    e2e_metrics = compute_prf(e2e_tp, e2e_fp, e2e_fn)
    extractor_metrics = compute_prf(extractor_tp, extractor_fp, extractor_fn)

    if all_candidates:
        y_cand_true = [cand["_overlaps_gold"] for cand in all_candidates]
        y_cand_pred = [int(p) for p in predictions]
        tn, fp, fn, tp = confusion_matrix(
            y_cand_true, y_cand_pred, labels=[0, 1]
        ).ravel()
        classifier_metrics = {
            "accuracy": round(float(accuracy_score(y_cand_true, y_cand_pred)), 4),
            "precision": round(
                float(precision_score(y_cand_true, y_cand_pred, zero_division=0)), 4
            ),
            "recall": round(
                float(recall_score(y_cand_true, y_cand_pred, zero_division=0)), 4
            ),
            "f1": round(
                float(f1_score(y_cand_true, y_cand_pred, zero_division=0)), 4
            ),
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        }
    else:
        classifier_metrics = {
            "accuracy": 0.0,
            "precision": 0.0,
            "recall": 0.0,
            "f1": 0.0,
            "tn": 0,
            "fp": 0,
            "fn": 0,
            "tp": 0,
        }

    model_label = metrics_data.get(
        "model_name",
        type(model.named_steps["classifier"]).__name__,
    )

    holdout_results = {
        "dataset": "CobuildX-AI/CredDetX",
        "split": "test",
        "documents": len(dataset),
        "total_gold_spans": total_gold_spans,
        "total_candidates_extracted": len(all_candidates),
        "extractor_only": extractor_metrics,
        "end_to_end": e2e_metrics,
        "classifier_on_candidates": classifier_metrics,
    }

    metrics_data["model"] = model_label
    metrics_data["threshold"] = threshold
    metrics_data["version"] = MODEL_VERSION
    metrics_data["sklearn_version"] = sklearn.__version__
    metrics_data["holdout_test"] = holdout_results

    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(METRICS_PATH, "w", encoding="utf-8") as file:
        json.dump(metrics_data, file, indent=4)

    print("\n========== HOLDOUT TEST RESULTS ==========")
    print(f"Model: {model_label} (version {MODEL_VERSION}, threshold {threshold})")
    print(
        f"Extractor only: Precision={extractor_metrics['precision']:.4f}, "
        f"Recall={extractor_metrics['recall']:.4f}, F1={extractor_metrics['f1']:.4f} "
        f"(TP={extractor_metrics['tp']}, FP={extractor_metrics['fp']}, FN={extractor_metrics['fn']})"
    )
    print(
        f"End-to-end:     Precision={e2e_metrics['precision']:.4f}, "
        f"Recall={e2e_metrics['recall']:.4f}, F1={e2e_metrics['f1']:.4f} "
        f"(TP={e2e_metrics['tp']}, FP={e2e_metrics['fp']}, FN={e2e_metrics['fn']})"
    )
    print(
        f"Classifier on candidates: Acc={classifier_metrics['accuracy']:.4f}, "
        f"Precision={classifier_metrics['precision']:.4f}, "
        f"Recall={classifier_metrics['recall']:.4f}, F1={classifier_metrics['f1']:.4f} "
        f"(TN={classifier_metrics['tn']}, FP={classifier_metrics['fp']}, "
        f"FN={classifier_metrics['fn']}, TP={classifier_metrics['tp']})"
    )
    print(f"Saved holdout metrics to {METRICS_PATH}")


if __name__ == "__main__":
    evaluate_holdout()
