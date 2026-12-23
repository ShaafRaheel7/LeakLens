
def mask_secret(value):
    value = str(value)

    if len(value) <= 8:
        return "*" * len(value)

    return value[:4] + "*" * (len(value) - 8) + value[-4:]


def generate_report(findings):
    print("\n========== LEAKLENS SCAN REPORT ==========")

    print(f"\nTotal secrets detected: {len(findings)}")

    if not findings:
        print("\nNo potential secrets found.")
        return

    for index, finding in enumerate(findings, 1):
        print(f"\nFinding #{index}")
        print("File:", finding["file"])
        print("Line:", finding["line"])
        print("Variable:", finding["variable_name"])
        print("Secret:", mask_secret(finding["value"]))

    print("\n========== SCAN COMPLETED ==========")
