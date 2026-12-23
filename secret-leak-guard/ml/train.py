
import os
import joblib
import pandas as pd

from sklearn.model_selection import GroupShuffleSplit
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix

from features import build_features


# Load dataset
df = pd.read_csv("data/generated/combined_dataset.csv")

X = build_features(df)
y = df["label"]
groups = df["group_id"]

# Split data without mixing document groups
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

# Select features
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

# Preprocessing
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

# Build model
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

# Train
print("Training model...")
model.fit(X_train, y_train)

# Evaluate
predictions = model.predict(X_test)

print("\nClassification Report:")
print(classification_report(y_test, predictions))

print("\nConfusion Matrix:")
print(confusion_matrix(y_test, predictions))

# Save model
os.makedirs("models", exist_ok=True)

joblib.dump(
    model,
    "models/secret_detector.joblib"
)

print("\nModel saved successfully!")
