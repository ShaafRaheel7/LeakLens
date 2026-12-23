
from intelligence.analyzer import analyze_repository
from intelligence.explainer import generate_explanation
from scanner.github import clone_repository

import os
import shutil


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
    analysis = analyze_repository(folder_path)

    print("Generating explanation...")
    explanation = generate_explanation(analysis)

    print("\nREPOSITORY EXPLANATION")
    print("======================")

    for key, value in explanation.items():
        print(f"\n{key.replace('_', ' ').title()}:")
        print(value)

finally:
    if temp_dir:
        shutil.rmtree(temp_dir, ignore_errors=True)
