
import csv
import random
import re
import string

from pathlib import Path
from datasets import load_dataset


# -----------------------------------------
# PROJECT PATHS AND SETTINGS
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_ROOT / "data" / "generated"

OUTPUT_FILE = OUTPUT_DIR / "combined_dataset.csv"

SYNTHETIC_SECRET_COUNT = 500
SYNTHETIC_HARMLESS_COUNT = 500

RANDOM_SEED = 42

rng = random.Random(RANDOM_SEED)


# -----------------------------------------
# DATASET COLUMNS
# -----------------------------------------

COLUMNS = [
    "value",
    "variable_name",
    "file_extension",
    "context",
    "label",
    "source",
    "category",
    "group_id"
]


# -----------------------------------------
# HELPER FUNCTIONS
# -----------------------------------------

def random_string(length):
    """Generate a random alphanumeric string."""

    characters = string.ascii_letters + string.digits

    return "".join(
        rng.choice(characters)
        for _ in range(length)
    )


def create_record(
    value,
    variable_name,
    file_extension,
    context,
    label,
    source,
    category,
    group_id
):
    """Create a standardized dataset record."""

    return {
        "value": value,
        "variable_name": variable_name,
        "file_extension": file_extension,
        "context": context,
        "label": label,
        "source": source,
        "category": category,
        "group_id": group_id
    }


# -----------------------------------------
# SYNTHETIC SECRET GENERATOR
# -----------------------------------------

def generate_secret():

    secret_types = [
        "API_KEY",
        "PASSWORD",
        "ACCESS_TOKEN",
        "SECRET_KEY",
        "DATABASE_PASSWORD",
        "CLIENT_SECRET",
        "PRIVATE_KEY"
    ]

    variable_name = rng.choice(secret_types)

    file_extensions = [
        ".py", ".js", ".php", ".json",
        ".yaml", ".env", ".java"
    ]

    file_extension = rng.choice(file_extensions)

    # Generate different types of fake credentials

    if variable_name == "PASSWORD":

        # Include weak and strong passwords
        if rng.random() < 0.25:
            value = rng.choice([
                "Summer2026!",
                "Admin@987654",
                "Welcome2026!",
                "MyPassword123!"
            ])
        else:
            value = random_string(rng.randint(12, 32))

    elif variable_name == "PRIVATE_KEY":

        # Fake private-key-like values, not usable keys
        value = "FAKE_PRIVATE_" + random_string(32)

    else:

        value = random_string(rng.randint(20, 40))

    context = (
        f'{variable_name} = "{value}"'
    )

    return create_record(
        value=value,
        variable_name=variable_name,
        file_extension=file_extension,
        context=context,
        label=1,
        source="synthetic",
        category=variable_name,
        group_id="synthetic_secret_" + random_string(12)
    )


# -----------------------------------------
# SYNTHETIC HARMLESS GENERATOR
# -----------------------------------------

def generate_harmless():

    harmless_types = [
        "API_KEY",
        "PASSWORD",
        "USER_ID",
        "SESSION_ID",
        "RANDOM_ID",
        "HASH",
        "EXAMPLE_TOKEN"
    ]

    variable_name = rng.choice(harmless_types)

    file_extensions = [
        ".py", ".js", ".php", ".json",
        ".yaml", ".env", ".java"
    ]

    file_extension = rng.choice(file_extensions)

    harmless_type = rng.choice([
        "placeholder",
        "identifier",
        "hash",
        "random_id",
        "example"
    ])

    if harmless_type == "placeholder":

        value = rng.choice([
            "your_api_key_here",
            "changeme",
            "example_value",
            "dummy_password",
            "replace_me",
            "your_secret_here"
        ])

    elif harmless_type == "identifier":

        value = str(rng.randint(100000, 999999999))

    elif harmless_type == "hash":

        value = "".join(
            rng.choice("0123456789abcdef")
            for _ in range(32)
        )

    elif harmless_type == "random_id":

        value = random_string(28)

    else:

        value = "example_" + random_string(15)

    context = (
        f'{variable_name} = "{value}"'
    )

    return create_record(
        value=value,
        variable_name=variable_name,
        file_extension=file_extension,
        context=context,
        label=0,
        source="synthetic",
        category=harmless_type,
        group_id="synthetic_harmless_" + random_string(12)
    )


# -----------------------------------------
# BUILD SYNTHETIC DATASET
# -----------------------------------------

def generate_synthetic_data():

    records = []

    print("\nGenerating synthetic secret examples...")

    for _ in range(SYNTHETIC_SECRET_COUNT):
        records.append(generate_secret())

    print("Generating harmless examples...")

    for _ in range(SYNTHETIC_HARMLESS_COUNT):
        records.append(generate_harmless())

    print("Synthetic examples generated:", len(records))

    return records


# -----------------------------------------
# CREDDETX DATASET IMPORTER
# -----------------------------------------

def extract_variable_name(text, start):

    # Look at the text immediately before a candidate
    # to identify its assignment variable.

    before = text[max(0, start - 200):start]

    matches = re.findall(
        r"""["']?([A-Za-z_][A-Za-z0-9_-]*)["']?
        \s*[:=]\s*["']?\s*$""",
        before,
        re.VERBOSE
    )

    if matches:
        return matches[-1]

    return "UNKNOWN"


def import_creddetx():

    records = []

    print("\nDownloading CredDetX dev split...")

    dataset = load_dataset(
        "CobuildX-AI/CredDetX",
        split="dev"
    )

    print("CredDetX documents:", len(dataset))

    for document in dataset:

        text = document["text"]

        document_id = document["id"]

        metadata = document.get("meta") or {}

        file_type = metadata.get("file_type", "unknown")

        if file_type and not file_type.startswith("."):
            file_type = "." + file_type

        # Extract positive secret spans
        for span in document.get("spans", []):

            start = span["start"]
            end = span["end"]

            value = text[start:end].strip()

            if not value:
                continue

            variable_name = extract_variable_name(
                text,
                start
            )

            records.append(
                create_record(
                    value=value,
                    variable_name=variable_name,
                    file_extension=file_type,
                    context=text[max(0, start - 100):min(len(text), end + 100)],
                    label=1,
                    source="CredDetX",
                    category=span.get("label", "UNKNOWN"),
                    group_id="creddetx_" + document_id
                )
            )

        # Extract annotated harmless lookalikes
        for negative in document.get("negatives", []):

            start = negative["start"]
            end = negative["end"]

            value = text[start:end].strip()

            if not value:
                continue

            variable_name = extract_variable_name(
                text,
                start
            )

            records.append(
                create_record(
                    value=value,
                    variable_name=variable_name,
                    file_extension=file_type,
                    context=text[max(0, start - 100):min(len(text), end + 100)],
                    label=0,
                    source="CredDetX",
                    category=negative.get("kind", "UNKNOWN"),
                    group_id="creddetx_" + document_id
                )
            )

    print("CredDetX candidate examples:", len(records))

    return records


# -----------------------------------------
# REMOVE DUPLICATES
# -----------------------------------------

def remove_duplicates(records):

    unique_records = []
    seen = set()

    for record in records:

        key = (
            record["value"],
            record["variable_name"],
            record["file_extension"],
            record["context"],
            record["label"],
            record["group_id"]
        )

        if key not in seen:

            seen.add(key)
            unique_records.append(record)

    print("\nDuplicates removed:", len(records) - len(unique_records))

    return unique_records


# -----------------------------------------
# SAVE FINAL CSV
# -----------------------------------------

def save_dataset(records):

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    with OUTPUT_FILE.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=COLUMNS
        )

        writer.writeheader()
        writer.writerows(records)

    print("\nDataset saved successfully!")
    print("Location:", OUTPUT_FILE)


# -----------------------------------------
# DISPLAY DATASET SUMMARY
# -----------------------------------------

def show_summary(records):

    secrets_count = sum(
        record["label"] == 1
        for record in records
    )

    harmless_count = sum(
        record["label"] == 0
        for record in records
    )

    synthetic_count = sum(
        record["source"] == "synthetic"
        for record in records
    )

    creddetx_count = sum(
        record["source"] == "CredDetX"
        for record in records
    )

    print("\n========== DATASET SUMMARY ==========")

    print("Total examples:", len(records))
    print("Secret examples:", secrets_count)
    print("Harmless examples:", harmless_count)

    print("\nDataset sources:")
    print("Synthetic:", synthetic_count)
    print("CredDetX:", creddetx_count)

    print("\n=====================================")


# -----------------------------------------
# MAIN FUNCTION
# -----------------------------------------

def main():

    print("SECRET LEAK GUARD")
    print("DATASET GENERATOR")

    synthetic_records = generate_synthetic_data()

    creddetx_records = import_creddetx()

    all_records = synthetic_records + creddetx_records

    all_records = remove_duplicates(all_records)

    rng.shuffle(all_records)

    save_dataset(all_records)

    show_summary(all_records)


if __name__ == "__main__":
    main()
