
import os
import re
import joblib
import pandas as pd

from ml.features import build_features


MODEL_PATH = "models/secret_detector.joblib"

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


def extract_secrets(file_path):
    findings = []

    try:
        with open(
            file_path,
            "r",
            encoding="utf-8",
            errors="ignore"
        ) as file:
            for line_number, line in enumerate(file, 1):

                match = re.search(
                    r"""(?i)(api[_-]?key|secret|password|token|access[_-]?key)\s*[:=]\s*['"]?([^'"\s,;]+)""",
                    line
                )

                if match:
                    value = match.group(2)

                    findings.append({
                        "value": value,
                        "variable_name": match.group(1),
                        "file_extension": os.path.splitext(file_path)[1],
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

            for record, prediction in zip(records, predictions):
                if prediction == 1:
                    findings.append(record)

    return findings
