
import os
import shutil

from scanner.github import clone_repository
from intelligence.engine import understand_repository


repo_url = "https://github.com/Anas-Ejaz/SmartInterviewAi"

folder_path = None
temp_dir = None

try:
    print("Cloning repository...")

    folder_path = clone_repository(repo_url)

    temp_dir = folder_path

    while not os.path.basename(temp_dir).startswith("leaklens_"):
        temp_dir = os.path.dirname(temp_dir)

    result = understand_repository(folder_path)

    print("\nREPOSITORY INTELLIGENCE REPORT")
    print("==============================")

    print("\nAPPLICATION EXPLANATION")
    print(result["explanation"])

    print("\nDETECTED TECHNOLOGIES")
    print(result["analysis"]["dependencies"])

    print("\nFUNCTION RELATIONSHIPS")

    for item in result["relationships"]:
        print(
            item["function"],
            "calls:",
            item["calls"]
        )

    print("\nAPPLICATION WORKFLOW")

    for item in result["workflow"]:
        print(
            item["function"],
            "-",
            item["description"]
        )

finally:
    if temp_dir:
        shutil.rmtree(temp_dir, ignore_errors=True)
