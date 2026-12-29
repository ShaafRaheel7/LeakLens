
import os
import re
from pathlib import Path
import joblib
import pandas as pd

from ml.features import build_candidate, build_features, normalize_file_extension


PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PROJECT_ROOT / "models" / "secret_detector.joblib"

SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx",
    ".java", ".cpp", ".c", ".cs", ".php",
    ".env", ".json", ".yaml", ".yml",
    ".toml", ".xml", ".ini", ".config"
}

IGNORE_DIRS = {
    ".git", ".venv", "venv", "node_modules",
    "__pycache__", "dist", "build"
}

SECRET_PATTERNS = [
    r"""(?i)(api[_-]?key|secret|password|passwd|token|access[_-]?key|auth[_-]?token|client[_-]?secret)\s*[:=]\s*['"]([^'"]{4,})['"]""",

    r"""(?i)(AKIA[0-9A-Z]{16})""",

    r"""(?i)(gh[pousr]_[A-Za-z0-9_]{20,})""",

    r"""(?i)(sk-[A-Za-z0-9_-]{20,})""",

    r"""-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"""
]


def extract_secrets_from_text(text, file_path):
    """Extract candidate secrets from source text using regex patterns."""
    findings = []
    seen = set()

    offset = 0
    for line_number, line in enumerate(text.splitlines(keepends=True), 1):

        for pattern in SECRET_PATTERNS:
            matches = re.finditer(pattern, line)

            for match in matches:
                groups = match.groups()

                if len(groups) >= 2:
                    variable = groups[0]
                    value_start = offset + match.start(2)
                    value_end = offset + match.end(2)
                else:
                    variable = "Unknown"
                    value_start = offset + match.start(0)
                    value_end = offset + match.end(0)

                candidate = build_candidate(
                    text,
                    value_start,
                    value_end,
                    file_path,
                    variable_name=variable,
                )

                key = (line_number, candidate["value"])

                if key in seen:
                    continue

                seen.add(key)

                candidate["file"] = str(file_path)
                candidate["line"] = line_number
                candidate["start"] = value_start
                candidate["end"] = value_end
                findings.append(candidate)

        offset += len(line)

    return findings


def extract_secrets(file_path):
    try:
        with open(
            file_path,
            "r",
            encoding="utf-8",
            errors="ignore"
        ) as file:
            text = file.read()

        return extract_secrets_from_text(text, file_path)

    except Exception as error:
        print(f"Could not read {file_path}: {error}")
        return []


def scan_repository(folder_path):
    model = joblib.load(MODEL_PATH)
    findings = []

    for root, dirs, files in os.walk(folder_path):

        dirs[:] = [
            d for d in dirs if d not in IGNORE_DIRS
        ]

        for filename in files:

            file_path = os.path.join(root, filename)

            extension = normalize_file_extension(filename)

            if extension not in SUPPORTED_EXTENSIONS:
                continue

            records = extract_secrets(file_path)

            if not records:
                continue

            df = pd.DataFrame(records)
            features = build_features(df)

            predictions = model.predict(features)
            probabilities = model.predict_proba(features)[:, 1]

            for record, prediction, confidence in zip(
                records, predictions, probabilities
            ):

                if prediction == 1:

                    record["confidence"] = round(
                        float(confidence) * 100, 2
                    )

                    findings.append(record)

    return findings
