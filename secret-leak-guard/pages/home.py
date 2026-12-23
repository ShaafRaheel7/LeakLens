
import streamlit as st
import os
import shutil
import re
import pandas as pd

from scanner.github import clone_repository
from scanner.scanner import scan_repository
from scanner.report import prepare_report
from intelligence.engine import understand_repository


def analyze_repository(folder):
    summary = {
        "name": os.path.basename(folder),
        "files": [],
        "languages": {},
        "readme": "",
        "errors": [],
        "folders": []
    }

    ignore_dirs = {
        ".git", ".venv", "venv", "node_modules",
        "__pycache__", "dist", "build"
    }

    language_extensions = {
        ".py": "Python",
        ".js": "JavaScript",
        ".jsx": "React",
        ".ts": "TypeScript",
        ".tsx": "React TypeScript",
        ".html": "HTML",
        ".css": "CSS",
        ".json": "JSON",
        ".md": "Markdown",
        ".java": "Java",
        ".cpp": "C++",
        ".c": "C",
        ".cs": "C#",
        ".php": "PHP"
    }

    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in ignore_dirs]

        relative_root = os.path.relpath(root, folder)

        if relative_root != ".":
            summary["folders"].append(relative_root)

        for file in files:
            file_path = os.path.join(root, file)
            relative_path = os.path.relpath(file_path, folder)

            summary["files"].append(relative_path)

            extension = os.path.splitext(file)[1].lower()
            language = language_extensions.get(extension)

            if language:
                summary["languages"][language] = (
                    summary["languages"].get(language, 0) + 1
                )

            if file.lower() == "readme.md":
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        summary["readme"] = f.read()
                except Exception as error:
                    summary["errors"].append(str(error))

    return summary


def show_scan_results():
    findings = st.session_state.get("findings", [])

    report = prepare_report(findings)

    st.subheader("Security Scan Results")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Files Analyzed", len(st.session_state.repo_summary["files"]))

    with col2:
        st.metric("Potential Secrets", len(findings))

    with col3:
        st.metric(
            "Analysis Errors",
            len(st.session_state.repo_summary.get("errors", []))
        )

    st.divider()

    if findings:
        st.warning("Potential exposed credentials were detected.")

        dataframe = pd.DataFrame(report)

        if not dataframe.empty:
            st.dataframe(dataframe, use_container_width=True)

    else:
        st.success("No potential secrets detected.")

    st.caption(
        "Note: Detection does not prove that a credential is active. "
        "Always verify findings manually."
    )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        if st.button("View Repository Summary", use_container_width=True):
            st.switch_page("pages/summary.py")

    with col2:
        if st.button("View Reports", use_container_width=True):
            st.switch_page("pages/reports.py")


st.title("LeakLens")
st.caption("AI-powered repository intelligence and secret leak detection")

st.divider()

st.subheader("Scan a GitHub Repository")

repo_url = st.text_input(
    "GitHub Repository URL",
    placeholder="https://github.com/username/repository"
)

if st.button("Scan Repository", use_container_width=True):

    if not repo_url.strip():
        st.error("Please enter a GitHub repository URL.")

    elif not re.match(
        r"^https://github\.com/[\w.-]+/[\w.-]+",
        repo_url.strip()
    ):
        st.error("Please enter a valid GitHub repository URL.")

    else:
        folder_path = None
        temp_root = None

        try:
            with st.spinner("Cloning repository..."):
                folder_path = clone_repository(repo_url.strip())

            if not folder_path or not os.path.exists(folder_path):
                raise Exception("Repository could not be cloned.")

            # Find temporary clone root for cleanup
            current = os.path.abspath(folder_path)

            while os.path.dirname(current) != current:
                if os.path.basename(current).startswith("leaklens_"):
                    temp_root = current
                    break

                current = os.path.dirname(current)

            # Basic repository information
            with st.spinner("Analyzing repository files..."):
                repo_summary = analyze_repository(folder_path)

            # Security scanning
            with st.spinner("Scanning for exposed credentials..."):
                findings = scan_repository(folder_path)

            # Repository intelligence
            intelligence_result = None
            intelligence_error = None

            try:
                with st.spinner("Understanding repository architecture..."):
                    intelligence_result = understand_repository(folder_path)

            except Exception as error:
                intelligence_error = str(error)

            # Save results
            st.session_state.findings = findings

            st.session_state.repo_info = {
                "url": repo_url.strip(),
                "name": repo_summary["name"],
                "file_count": len(repo_summary["files"])
            }

            st.session_state.repo_summary = repo_summary
            st.session_state.repo_intelligence = intelligence_result
            st.session_state.intelligence_error = intelligence_error

            st.success("Repository analysis completed successfully!")

        except Exception as error:
            st.error(f"Something went wrong: {error}")

        finally:
            if temp_root and os.path.exists(temp_root):
                shutil.rmtree(temp_root, ignore_errors=True)

if st.session_state.get("repo_info"):
    st.divider()
    show_scan_results()
