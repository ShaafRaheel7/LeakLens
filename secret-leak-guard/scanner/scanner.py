
import os
import re
from pathlib import Path
import joblib
import pandas as pd

from ml.features import build_features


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


def extract_secrets(file_path):
    findings = []
    seen = set()

    try:
        with open(
            file_path,
            "r",
            encoding="utf-8",
            errors="ignore"
        ) as file:

            for line_number, line in enumerate(file, 1):

                for pattern in SECRET_PATTERNS:
                    matches = re.finditer(pattern, line)

                    for match in matches:
                        groups = match.groups()

                        if len(groups) >= 2:
                            variable = groups[0]
                            value = groups[1]
                        else:
                            variable = "Unknown"
                            value = match.group(0)

                        key = (line_number, value)

                        if key in seen:
                            continue

                        seen.add(key)

                        findings.append({
                            "value": value,
                            "variable_name": variable,
                            "file_extension": os.path.splitext(file_path)[1].lower(),
                            "context": line.strip(),
                            "file": file_path,
                            "line": line_number
                        })

    except Exception as error:
        print(f"Could not read {file_path}: {error}")

    return findings


def scan_repository(folder_path):
    model = joblib.load(MODEL_PATH)
    findings = []

    for root, dirs, files in os.walk(folder_path):

        dirs[:] = [
            d for d in dirs if d not in IGNORE_DIRS
        ]

        for filename in files:

            file_path = os.path.join(root, filename)

            extension = os.path.splitext(filename)[1].lower()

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
