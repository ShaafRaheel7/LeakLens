
import os
import shutil

from scanner.github import clone_repository
from intelligence.relationships import analyze_relationships


repo_url = "https://github.com/Anas-Ejaz/SmartInterviewAi"

folder_path = None
temp_dir = None

try:
    print("Cloning repository...")
    folder_path = clone_repository(repo_url)

    temp_dir = folder_path

    while not os.path.basename(temp_dir).startswith("leaklens_"):
        temp_dir = os.path.dirname(temp_dir)

    print("Analyzing function relationships...")

    relationships = analyze_relationships(folder_path)

    for item in relationships:
        print(f"\nFunction: {item['function']}")
        print(f"File: {item['file']}")
        print(f"Calls: {item['calls']}")

finally:
    if temp_dir:
        shutil.rmtree(temp_dir, ignore_errors=True)
