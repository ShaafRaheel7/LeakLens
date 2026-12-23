
import os
import json
import csv
from datetime import datetime


def mask_secret(value):
    value = str(value)

    if len(value) <= 8:
        return "*" * len(value)

    return value[:4] + "*" * (len(value) - 8) + value[-4:]


def get_severity(variable):
    variable = variable.lower()

    if any(word in variable for word in [
        "private_key", "password", "secret",
        "api_key", "token", "access_key"
    ]):
        return "HIGH"

    if "auth" in variable:
        return "MEDIUM"

    return "LOW"


def prepare_report(findings):
    results = []

    for finding in findings:
        results.append({
            "file": finding["file"],
            "line": finding["line"],
            "variable": finding["variable_name"],
            "masked_secret": mask_secret(finding["value"]),
            "severity": get_severity(finding["variable_name"]),
            "confidence": finding.get("confidence", 0)
        })

    return results


def export_json(findings):
    os.makedirs("reports", exist_ok=True)

    path = "reports/scan_report.json"

    report = {
        "scan_date": datetime.now().isoformat(),
        "total_findings": len(findings),
        "findings": prepare_report(findings)
    }

    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("JSON report saved:", path)


def export_csv(findings):
    os.makedirs("reports", exist_ok=True)

    path = "reports/scan_report.csv"

    results = prepare_report(findings)

    fields = [
        "file", "line", "variable",
        "masked_secret", "severity", "confidence"
    ]

    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    print("CSV report saved:", path)


def generate_report(findings):
    print("\n========== LEAKLENS SCAN REPORT ==========")
    print("Total secrets detected:", len(findings))

    for index, finding in enumerate(findings, 1):
        severity = get_severity(finding["variable_name"])

        print(f"\nFinding #{index}")
        print("Severity:", severity)
        print("File:", finding["file"])
        print("Line:", finding["line"])
        print("Variable:", finding["variable_name"])
        print("AI Confidence:", f'{finding.get("confidence", 0)}%')
        print("Secret:", mask_secret(finding["value"]))

    if not findings:
        print("\nNo potential secrets found.")

    export_json(findings)
    export_csv(findings)

    print("\n========== SCAN COMPLETED ==========")
