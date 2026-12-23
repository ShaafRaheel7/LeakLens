
import os
import shutil

from intelligence.analyzer import analyze_repository
from scanner.github import clone_repository


repo_url = "https://github.com/Anas-Ejaz/SmartInterviewAi"

folder_path = None
temp_dir = None

try:
    print("Cloning repository...")

    folder_path = clone_repository(repo_url)

    temp_dir = folder_path

    while not os.path.basename(temp_dir).startswith("leaklens_"):
        temp_dir = os.path.dirname(temp_dir)

    print("Analyzing repository...")

    result = analyze_repository(folder_path)

    print("\nREPOSITORY ANALYSIS")
    print("===================")

    for key, value in result.items():
        print(f"\n{key}:")
        print(value)

finally:
    if temp_dir:
        shutil.rmtree(temp_dir, ignore_errors=True)
