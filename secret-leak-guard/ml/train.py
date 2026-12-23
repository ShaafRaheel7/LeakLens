
import json
import joblib
import pandas as pd

from pathlib import Path

from sklearn.model_selection import GroupShuffleSplit
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    log_loss,
    roc_auc_score,
    average_precision_score,
    balanced_accuracy_score,
    matthews_corrcoef,
    roc_curve,
    precision_recall_curve
)

from features import build_features


# ---------------------------------
# Project Paths
# ---------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = BASE_DIR / "data" / "generated" / "combined_dataset.csv"
MODEL_PATH = BASE_DIR / "models" / "secret_detector.joblib"
METRICS_PATH = BASE_DIR / "models" / "model_metrics.json"


# ---------------------------------
# Load Dataset
# ---------------------------------

print("Loading dataset...")

df = pd.read_csv(DATASET_PATH)

X = build_features(df)
y = df["label"]
groups = df["group_id"]


# ---------------------------------
# Dataset Information
# ---------------------------------

total_samples = len(df)

class_distribution = {
    str(int(label)): int(count)
    for label, count in y.value_counts().items()
}


# ---------------------------------
# Group-Based Train/Test Split
# ---------------------------------

splitter = GroupShuffleSplit(
    n_splits=1,
    test_size=0.2,
    random_state=42
)

train_idx, test_idx = next(
    splitter.split(X, y, groups)
)

X_train = X.iloc[train_idx]
X_test = X.iloc[test_idx]

y_train = y.iloc[train_idx]
y_test = y.iloc[test_idx]


# ---------------------------------
# Select Features
# ---------------------------------

numeric_columns = [
    "value_length",
    "entropy",
    "uppercase_ratio",
    "digit_ratio",
    "special_char_ratio",
    "is_placeholder",
    "secret_variable_name",
    "has_assignment",
    "placeholder_context"
]


# ---------------------------------
# Preprocessing
# ---------------------------------

preprocessor = ColumnTransformer([
    (
        "text",
        TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=5000,
            sublinear_tf=True
        ),
        "combined_text"
    ),
    (
        "numeric",
        StandardScaler(),
        numeric_columns
    )
])


# ---------------------------------
# Build Model
# ---------------------------------

model = Pipeline([
    ("preprocessor", preprocessor),
    (
        "classifier",
        LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            random_state=42
        )
    )
])


# ---------------------------------
# Train Model
# ---------------------------------

print("\nTraining Logistic Regression model...")

model.fit(X_train, y_train)


# ---------------------------------
# Predictions
# ---------------------------------

train_predictions = model.predict(X_train)
test_predictions = model.predict(X_test)

train_probabilities = model.predict_proba(X_train)[:, 1]
test_probabilities = model.predict_proba(X_test)[:, 1]


# ---------------------------------
# Calculate Metrics
# ---------------------------------

print("\nCalculating evaluation metrics...")

train_loss = log_loss(
    y_train,
    model.predict_proba(X_train),
    labels=[0, 1]
)

validation_loss = log_loss(
    y_test,
    model.predict_proba(X_test),
    labels=[0, 1]
)

accuracy = accuracy_score(y_test, test_predictions)

precision = precision_score(
    y_test,
    test_predictions,
    zero_division=0
)

recall = recall_score(
    y_test,
    test_predictions,
    zero_division=0
)

f1 = f1_score(
    y_test,
    test_predictions,
    zero_division=0
)

roc_auc = roc_auc_score(y_test, test_probabilities)

pr_auc = average_precision_score(
    y_test,
    test_probabilities
)

balanced_accuracy = balanced_accuracy_score(
    y_test,
    test_predictions
)

mcc = matthews_corrcoef(
    y_test,
    test_predictions
)


# ---------------------------------
# Confusion Matrix
# ---------------------------------

matrix = confusion_matrix(
    y_test,
    test_predictions,
    labels=[0, 1]
)


# ---------------------------------
# Classification Report
# ---------------------------------

report = classification_report(
    y_test,
    test_predictions,
    labels=[0, 1],
    target_names=["Harmless", "Secret"],
    output_dict=True,
    zero_division=0
)


# ---------------------------------
# ROC Curve Data
# ---------------------------------

fpr, tpr, roc_thresholds = roc_curve(
    y_test,
    test_probabilities
)


# ---------------------------------
# Precision-Recall Curve Data
# ---------------------------------

pr_precision, pr_recall, pr_thresholds = precision_recall_curve(
    y_test,
    test_probabilities
)


# ---------------------------------
# Prepare Evaluation Results
# ---------------------------------

metrics = {
    "model_name": "Logistic Regression",
    "model_type": "Binary Classification",

    "dataset": {
        "total_samples": total_samples,
        "training_samples": len(train_idx),
        "validation_samples": len(test_idx),
        "class_distribution": class_distribution,
        "training_class_distribution": {
            str(int(label)): int(count)
            for label, count in y_train.value_counts().items()
        },
        "validation_class_distribution": {
            str(int(label)): int(count)
            for label, count in y_test.value_counts().items()
        }
    },

    "performance": {
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1),
        "training_loss": float(train_loss),
        "validation_loss": float(validation_loss),
        "roc_auc": float(roc_auc),
        "pr_auc": float(pr_auc),
        "balanced_accuracy": float(balanced_accuracy),
        "mcc": float(mcc)
    },

    "confusion_matrix": matrix.tolist(),

    "classification_report": report,

    "roc_curve": {
        "fpr": fpr.tolist(),
        "tpr": tpr.tolist()
    },

    "precision_recall_curve": {
        "precision": pr_precision.tolist(),
        "recall": pr_recall.tolist()
    },

    "configuration": {
        "algorithm": "LogisticRegression",
        "max_iter": 1000,
        "class_weight": "balanced",
        "random_state": 42,
        "split_method": "GroupShuffleSplit",
        "validation_size": 0.2
    }
}


# ---------------------------------
# Save Model and Metrics
# ---------------------------------

MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

joblib.dump(model, MODEL_PATH)

with open(METRICS_PATH, "w", encoding="utf-8") as file:
    json.dump(metrics, file, indent=4)


# ---------------------------------
# Display Results
# ---------------------------------

print("\nMODEL EVALUATION")
print("================")

print(f"Accuracy: {accuracy:.4f}")
print(f"Precision: {precision:.4f}")
print(f"Recall: {recall:.4f}")
print(f"F1-score: {f1:.4f}")

print(f"\nTraining Loss: {train_loss:.4f}")
print(f"Validation Loss: {validation_loss:.4f}")

print(f"\nROC-AUC: {roc_auc:.4f}")
print(f"PR-AUC: {pr_auc:.4f}")
print(f"Balanced Accuracy: {balanced_accuracy:.4f}")
print(f"MCC: {mcc:.4f}")

print("\nCLASSIFICATION REPORT")
print("=====================")

print(
    classification_report(
        y_test,
        test_predictions,
        target_names=["Harmless", "Secret"],
        zero_division=0
    )
)

print("\nCONFUSION MATRIX")
print("================")

print(matrix)

print("\nModel saved successfully!")
print(f"Model path: {MODEL_PATH}")
print(f"Metrics saved: {METRICS_PATH}")
