
import re
import math
from pathlib import Path

SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".php", ".java", ".cs", ".c", ".cpp",
    ".h", ".go", ".rb", ".json", ".yaml",
    ".yml", ".toml", ".ini"
}

SKIP_DIRECTORIES = {
    ".git", ".venv", "venv", "__pycache__",
    "node_modules", "dist", "build"
}

SENSITIVE_NAME = re.compile(
    r"api[_-]?key|secret|token|password|passwd|"
    r"private[_-]?key|access[_-]?key",
    re.IGNORECASE
)

# Detect quoted assignments in common programming languages
ASSIGNMENT_PATTERN = re.compile(
    r"""(?P<name>["']?[A-Za-z_][A-Za-z0-9_-]*["']?)
    \s*[:=]\s*
    (?P<quote>["'])(?P<value>.*?)(?P=quote)""",
    re.VERBOSE
)

# Selected recognizable token formats
TOKEN_PATTERN = re.compile(
    r"gh[pousr]_[A-Za-z0-9]{20,}|"
    r"github_pat_[A-Za-z0-9_]{20,}|"
    r"AKIA[0-9A-Z]{16}|"
    r"sk-[A-Za-z0-9]{20,}"
)

PLACEHOLDERS = {
    "example", "changeme", "your_key",
    "your_secret", "dummy", "placeholder",
    "replace_me", "test", "sample"
}

def calculate_entropy(value):
    """Calculate Shannon entropy."""

    if not value:
        return 0.0

    entropy = 0.0

    for char in set(value):
        probability = value.count(char) / len(value)
        entropy -= probability * math.log2(probability)

    return round(entropy, 2)

def mask_secret(value):
    """Return a masked version of a suspicious value."""

    if len(value) <= 6:
        return "*" * len(value)

    return value[:3] + "*" * (len(value) - 6) + value[-3:]

def is_placeholder(value):
    """Identify common harmless placeholder values."""

    lowered = value.lower()

    return any(word in lowered for word in PLACEHOLDERS)

def scan_line(line, line_number, file_name):
    """Scan one line and return suspicious findings."""

    findings = []

    # Search for suspicious assignments
    for match in ASSIGNMENT_PATTERN.finditer(line):

        variable = match.group("name").strip("\"'")
        value = match.group("value").strip()

        if len(value) < 6:
            continue

        if is_placeholder(value):
            continue

        sensitive_name = bool(
            SENSITIVE_NAME.search(variable)
        )

        known_token = bool(
            TOKEN_PATTERN.fullmatch(value)
        )

        entropy = calculate_entropy(value)

        # High entropy is an additional signal,
        # not proof that a string is a secret.
        high_entropy = (
            len(value) >= 20 and entropy >= 3.5
        )

        if sensitive_name or known_token or high_entropy:

            reasons = []

            if sensitive_name:
                reasons.append("Sensitive variable name")

            if known_token:
                reasons.append("Recognized token format")

            if high_entropy:
                reasons.append("High-entropy value")

            findings.append({
                "file": str(file_name),
                "line": line_number,
                "variable": variable,
                "masked_secret": mask_secret(value),
                "entropy": entropy,
                "risk": "High" if sensitive_name or known_token
                        else "Medium",
                "reason": ", ".join(reasons)
            })

    # Search for recognizable tokens outside assignments too
    for match in TOKEN_PATTERN.finditer(line):

        value = match.group()

        # Avoid duplicate reporting
        already_found = any(
            item["masked_secret"] == mask_secret(value)
            for item in findings
        )

        if not already_found:

            findings.append({
                "file": str(file_name),
                "line": line_number,
                "variable": "Unknown",
                "masked_secret": mask_secret(value),
                "entropy": calculate_entropy(value),
                "risk": "High",
                "reason": "Recognized token format"
            })

    return findings

def scan_file(file_path):
    """Scan an individual source-code file."""

    file_path = Path(file_path)
    findings = []

    try:
        with file_path.open(
            "r",
            encoding="utf-8",
            errors="replace"
        ) as file:

            for line_number, line in enumerate(file, start=1):

                findings.extend(
                    scan_line(
                        line,
                        line_number,
                        file_path.name
                    )
                )

    except OSError as error:
        print(f"Unable to read {file_path}: {error}")

    return findings

def scan_path(path):
    """Scan a single file or an entire directory."""

    path = Path(path)
    findings = []

    if path.is_file():
        return scan_file(path)

    if not path.is_dir():
        raise ValueError("Provided path does not exist.")

    for file_path in path.rglob("*"):

        if not file_path.is_file():
            continue

        if any(
            part in SKIP_DIRECTORIES
            for part in file_path.parts
        ):
            continue

        is_env_file = (
            file_path.name == ".env"
            or file_path.name.startswith(".env.")
        )

        if (
            file_path.suffix.lower() in SUPPORTED_EXTENSIONS
            or is_env_file
        ):

            findings.extend(scan_file(file_path))

    return findings