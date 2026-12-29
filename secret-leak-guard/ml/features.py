
import math
import re
from pathlib import Path
import pandas as pd

from collections import Counter


# -----------------------------------------
# PLACEHOLDER DETECTION
# -----------------------------------------

PLACEHOLDERS = [
    "your_api_key_here",
    "your_secret_here",
    "example_value",
    "dummy_password",
    "replace_me",
    "changeme",
    "placeholder",
    "sample",
    "fake",
    "test",
    "demo"
]


def is_placeholder(value):
    """Check whether a value looks like a placeholder."""

    value = str(value).lower().strip()

    return any(
        placeholder in value
        for placeholder in PLACEHOLDERS
    )


# -----------------------------------------
# ENTROPY CALCULATION
# -----------------------------------------

def calculate_entropy(value):
    """
    Calculate Shannon entropy.

    Higher entropy generally means more randomness.
    """

    value = str(value)

    if not value:
        return 0.0

    frequency = Counter(value)

    entropy = 0.0

    for count in frequency.values():

        probability = count / len(value)

        entropy -= probability * math.log2(probability)

    return entropy


# -----------------------------------------
# TEXT FEATURE EXTRACTION
# -----------------------------------------

def build_text_features(df):
    """
    Combine important textual information
    into one text field for TF-IDF.
    """

    result = pd.DataFrame(index=df.index)

    result["combined_text"] = (
        " VALUE "
        + df["value"].fillna("").astype(str)
        + " VARIABLE "
        + df["variable_name"].fillna("").astype(str)
        + " EXTENSION "
        + df["file_extension"].fillna("").astype(str)
        + " CONTEXT "
        + df["context"].fillna("").astype(str)
    )

    return result


# -----------------------------------------
# NUMERIC FEATURE EXTRACTION
# -----------------------------------------

def build_numeric_features(df):
    """
    Extract numerical characteristics
    from each candidate value and its context.
    """

    result = pd.DataFrame(index=df.index)

    values = df["value"].fillna("").astype(str)

    variable_names = (
        df["variable_name"].fillna("").astype(str)
    )

    contexts = df["context"].fillna("").astype(str)

    # 1. Length of candidate value

    result["value_length"] = values.str.len()

    # 2. Entropy / randomness

    result["entropy"] = values.apply(calculate_entropy)

    # 3. Uppercase character ratio

    result["uppercase_ratio"] = values.apply(
        lambda x: sum(c.isupper() for c in x) / max(len(x), 1)
    )

    # 4. Digit ratio

    result["digit_ratio"] = values.apply(
        lambda x: sum(c.isdigit() for c in x) / max(len(x), 1)
    )

    # 5. Special character ratio

    result["special_char_ratio"] = values.apply(
        lambda x: sum(not c.isalnum() for c in x) / max(len(x), 1)
    )

    # 6. Is the value a placeholder?

    result["is_placeholder"] = values.apply(
        is_placeholder
    ).astype(int)

    # 7. Does the variable name indicate a secret?

    secret_keywords = re.compile(
        r"secret|password|passwd|token|api.?key|"
        r"credential|private.?key|auth",
        re.IGNORECASE
    )

    result["secret_variable_name"] = (
        variable_names.apply(
            lambda x: bool(secret_keywords.search(x))
        ).astype(int)
    )

    # 8. Does the context contain assignment syntax?

    result["has_assignment"] = contexts.apply(
        lambda x: bool(re.search(r"[:=]", x))
    ).astype(int)

    # 9. Does the value contain common placeholder wording?

    result["placeholder_context"] = contexts.apply(
        lambda x: int(
            bool(re.search(
                r"example|dummy|placeholder|replace.?me|"
                r"your.?key|fake.?secret",
                x,
                re.IGNORECASE
            ))
        )
    )

    return result


# -----------------------------------------
# COMPLETE FEATURE BUILDER
# -----------------------------------------

def build_features(df):
    """
    Build both text and numeric features.
    """

    text_features = build_text_features(df)

    numeric_features = build_numeric_features(df)

    combined_features = pd.concat(
        [text_features, numeric_features],
        axis=1
    )

    return combined_features


# -----------------------------------------
# SHARED CANDIDATE BUILDER
# -----------------------------------------

CONTEXT_WINDOW = 100


def normalize_file_extension(file_path_or_type):
    """Normalize a file path or extension, treating .env and .env.* as '.env'."""
    if not file_path_or_type:
        return ".unknown"

    name = Path(str(file_path_or_type)).name.lower()
    if name == ".env" or name.startswith(".env."):
        return ".env"

    suffix = Path(name).suffix.lower()
    if suffix:
        return suffix

    return name if name.startswith(".") else f".{name}"


def extract_variable_name(text, start):
    """Look immediately before a candidate span to identify its assignment variable."""
    before = text[max(0, start - 200):start]

    matches = re.findall(
        r"""["']?([A-Za-z_][A-Za-z0-9_-]*)["']?
        \s*[:=]\s*["']?\s*$""",
        before,
        re.VERBOSE,
    )

    if matches:
        return matches[-1]

    return "UNKNOWN"


def build_candidate(
    text,
    start,
    end,
    file_path_or_type,
    variable_name=None,
    context_window=CONTEXT_WINDOW,
):
    """Build standardized value, variable_name, file_extension, and context fields."""
    value = text[start:end].strip()
    if variable_name is None:
        variable_name = extract_variable_name(text, start)

    context = text[max(0, start - context_window):min(len(text), end + context_window)]

    return {
        "value": value,
        "variable_name": variable_name,
        "file_extension": normalize_file_extension(file_path_or_type),
        "context": context,
    }


# -----------------------------------------
# QUICK TEST
# -----------------------------------------

if __name__ == "__main__":

    print("SECRET LEAK GUARD")
    print("FEATURE ENGINEERING TEST")

    dataset_path = (
        Path(__file__).resolve().parent.parent
        / "data"
        / "generated"
        / "combined_dataset.csv"
    )

    df = pd.read_csv(dataset_path)

    features = build_features(df)

    print("\nOriginal dataset shape:")
    print(df.shape)

    print("\nNew feature dataset shape:")
    print(features.shape)

    print("\nFeature columns:")

    for column in features.columns:
        print("-", column)

    print("\nFirst 5 feature records:")
    print(features.head())

    print("\nMissing feature values:")
    print(features.isnull().sum().sum())

    print("\nFeature extraction completed!")
