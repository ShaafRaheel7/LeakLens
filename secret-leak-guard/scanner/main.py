
import os
import shutil

from scanner.scanner import scan_repository
from scanner.report import generate_report
from scanner.github import clone_repository


def main():
    repository = input(
        "Enter GitHub URL or local path: "
    ).strip()

    temp_dir = None

    try:
        if repository.startswith(
            ("https://github.com/", "https://www.github.com/")
        ):
            folder_path = clone_repository(repository)
            temp_dir = folder_path
        else:
            folder_path = repository

        if not os.path.isdir(folder_path):
            print("Invalid repository path!")
            return

        print("\nScanning repository...")

        findings = scan_repository(folder_path)
        generate_report(findings)

    except Exception as error:
        print(error)

    finally:
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
