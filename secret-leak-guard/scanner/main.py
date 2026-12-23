
import os

from scanner.scanner import scan_repository
from scanner.report import generate_report


def main():
    folder_path = input("Enter repository path: ").strip()

    if not os.path.isdir(folder_path):
        print("Invalid repository path!")
        return

    print("\nScanning repository...")

    findings = scan_repository(folder_path)

    generate_report(findings)


if __name__ == "__main__":
    main()
