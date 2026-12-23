
import json
import streamlit as st
import pandas as pd

from pathlib import Path


# ---------------------------------
# Page Setup
# ---------------------------------

st.title("📊 Model Evaluation")

st.caption(
    "Performance analysis and evaluation of the LeakLens "
    "machine learning model."
)

st.divider()


# ---------------------------------
# Load Saved Metrics
# ---------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

METRICS_PATH = BASE_DIR / "models" / "model_metrics.json"

if not METRICS_PATH.exists():

    st.warning("Model evaluation data is not available yet.")

    st.info(
        "Train your model first using: "
        "`python ml/train.py`"
    )

    st.stop()


with open(METRICS_PATH, "r", encoding="utf-8") as file:
    metrics = json.load(file)


performance = metrics["performance"]
dataset = metrics["dataset"]


# ---------------------------------
# Model Information
# ---------------------------------

st.header("Model Information")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Algorithm", metrics["model_name"])

with col2:
    st.metric("Model Type", "Binary Classification")

with col3:
    st.metric("Total Samples", dataset["total_samples"])


st.divider()


# ---------------------------------
# Main Performance Metrics
# ---------------------------------

st.header("Performance Metrics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Accuracy",
        f"{performance['accuracy'] * 100:.2f}%"
    )

with col2:
    st.metric(
        "Precision",
        f"{performance['precision'] * 100:.2f}%"
    )

with col3:
    st.metric(
        "Recall",
        f"{performance['recall'] * 100:.2f}%"
    )

with col4:
    st.metric(
        "F1-Score",
        f"{performance['f1_score'] * 100:.2f}%"
    )


st.divider()


# ---------------------------------
# Training and Validation Loss
# ---------------------------------

st.header("Training vs Validation Loss")

col1, col2 = st.columns(2)

with col1:
    st.metric(
        "Training Loss",
        f"{performance['training_loss']:.4f}"
    )

with col2:
    st.metric(
        "Validation Loss",
        f"{performance['validation_loss']:.4f}"
    )


st.caption(
    "Loss is calculated using Log Loss. Lower values generally "
    "indicate better probability predictions. These are final "
    "training and holdout measurements, not epoch-by-epoch values."
)


# ---------------------------------
# Additional Metrics
# ---------------------------------

st.header("Additional Evaluation Metrics")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "ROC-AUC",
        f"{performance['roc_auc']:.4f}"
    )

with col2:
    st.metric(
        "PR-AUC",
        f"{performance['pr_auc']:.4f}"
    )

with col3:
    st.metric(
        "Balanced Accuracy",
        f"{performance['balanced_accuracy']:.4f}"
    )

col1, col2 = st.columns(2)

with col1:
    st.metric(
        "Matthews Correlation (MCC)",
        f"{performance['mcc']:.4f}"
    )

with col2:
    st.metric(
        "Validation Samples",
        dataset["validation_samples"]
    )


st.divider()


# ---------------------------------
# Confusion Matrix
# ---------------------------------

st.header("Confusion Matrix")

matrix = metrics["confusion_matrix"]

matrix_df = pd.DataFrame(
    matrix,
    index=["Actual Harmless", "Actual Secret"],
    columns=["Predicted Harmless", "Predicted Secret"]
)

st.dataframe(
    matrix_df,
    use_container_width=True
)

st.caption(
    "Rows represent actual classes. Columns represent predicted classes."
)

col1, col2 = st.columns(2)

with col1:
    st.metric("True Negatives", matrix[0][0])
    st.metric("False Positives", matrix[0][1])

with col2:
    st.metric("False Negatives", matrix[1][0])
    st.metric("True Positives", matrix[1][1])


st.divider()


# ---------------------------------
# ROC Curve
# ---------------------------------

st.header("ROC Curve")

roc_data = metrics["roc_curve"]

roc_df = pd.DataFrame({
    "False Positive Rate": roc_data["fpr"],
    "True Positive Rate": roc_data["tpr"]
})

st.line_chart(
    roc_df,
    x="False Positive Rate",
    y="True Positive Rate"
)

st.metric(
    "ROC-AUC Score",
    f"{performance['roc_auc']:.4f}"
)


st.divider()


# ---------------------------------
# Precision-Recall Curve
# ---------------------------------

st.header("Precision-Recall Curve")

pr_data = metrics["precision_recall_curve"]

pr_df = pd.DataFrame({
    "Recall": pr_data["recall"],
    "Precision": pr_data["precision"]
})

st.line_chart(
    pr_df,
    x="Recall",
    y="Precision"
)

st.metric(
    "PR-AUC Score",
    f"{performance['pr_auc']:.4f}"
)


st.divider()


# ---------------------------------
# Dataset Distribution
# ---------------------------------

st.header("Dataset Distribution")

distribution = dataset["class_distribution"]

distribution_df = pd.DataFrame({
    "Class": [
        "Harmless",
        "Secret"
    ],
    "Samples": [
        distribution.get("0", 0),
        distribution.get("1", 0)
    ]
})

st.bar_chart(
    distribution_df,
    x="Class",
    y="Samples"
)


col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Total Samples",
        dataset["total_samples"]
    )

with col2:
    st.metric(
        "Training Samples",
        dataset["training_samples"]
    )

with col3:
    st.metric(
        "Validation Samples",
        dataset["validation_samples"]
    )


st.divider()


# ---------------------------------
# Classification Report
# ---------------------------------

st.header("Classification Report")

report = metrics["classification_report"]

report_df = pd.DataFrame(report).transpose()

st.dataframe(
    report_df.round(4),
    use_container_width=True
)


st.divider()


# ---------------------------------
# Model Configuration
# ---------------------------------

st.header("Model Configuration")

configuration = metrics["configuration"]

for key, value in configuration.items():
    st.write(f"**{key.replace('_', ' ').title()}:** {value}")


st.caption(
    "These metrics represent the saved evaluation run. "
    "Retrain the model to update them."
)
