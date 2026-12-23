
import os
import re
import json
from collections import Counter


IGNORE_DIRS = {
    ".git", ".venv", "venv", "node_modules",
    "__pycache__", "dist", "build"
}

SUPPORTED_FILES = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".java", ".php", ".cs"
}


def analyze_repository(folder):

    result = {
        "languages": Counter(),
        "frameworks": set(),
        "features": set(),
        "roles": set(),
        "routes": [],
        "classes": [],
        "functions": [],
        "dependencies": set(),
        "files_analyzed": 0
    }

    patterns = {
        "authentication": r"login|logout|authenticate|register|jwt",
        "database": r"mongoose|sequelize|sqlalchemy|database|mongodb",
        "file_upload": r"upload|multer|fileinput",
        "payments": r"payment|stripe|paypal",
        "ai_features": r"gemini|openai|tensorflow|sklearn|pytorch",
        "messaging": r"message|chat|notification",
        "education": r"student|teacher|classroom|course|assignment",
        "interviews": r"interview|candidate|question|assessment"
    }

    role_patterns = {
        "Teacher": r"\bteacher\b",
        "Student": r"\bstudent\b",
        "Admin": r"\badmin\b",
        "User": r"\buser\b",
        "Candidate": r"\bcandidate\b"
    }

    for root, dirs, files in os.walk(folder):

        dirs[:] = [
            d for d in dirs if d not in IGNORE_DIRS
        ]

        for filename in files:

            extension = os.path.splitext(filename)[1].lower()
            path = os.path.join(root, filename)

            # Analyze source code
            if extension in SUPPORTED_FILES:

                try:
                    with open(
                        path,
                        "r",
                        encoding="utf-8",
                        errors="ignore"
                    ) as file:
                        content = file.read(300000)

                except OSError:
                    continue

                result["files_analyzed"] += 1

                language = {
                    ".py": "Python",
                    ".js": "JavaScript",
                    ".jsx": "React",
                    ".ts": "TypeScript",
                    ".tsx": "React TypeScript",
                    ".java": "Java",
                    ".php": "PHP",
                    ".cs": "C#"
                }.get(extension)

                if language:
                    result["languages"][language] += 1

                for feature, pattern in patterns.items():
                    if re.search(pattern, content, re.IGNORECASE):
                        result["features"].add(feature)

                for role, pattern in role_patterns.items():
                    if re.search(pattern, content, re.IGNORECASE):
                        result["roles"].add(role)

                if re.search(r"mongoose|mongodb", content, re.I):
                    result["frameworks"].add("MongoDB")

                if re.search(r"express\s*\(", content, re.I):
                    result["frameworks"].add("Express.js")

                if re.search(r"from\s+react|import\s+React", content, re.I):
                    result["frameworks"].add("React")

                if re.search(r"from\s+django|import\s+django", content, re.I):
                    result["frameworks"].add("Django")

                if re.search(r"from\s+flask|import\s+flask", content, re.I):
                    result["frameworks"].add("Flask")

                classes = re.findall(
                    r"\bclass\s+([A-Za-z_]\w*)",
                    content
                )

                functions = re.findall(
                    r"\b(?:def|function)\s+([A-Za-z_]\w*)",
                    content
                )

                result["classes"].extend(classes[:20])
                result["functions"].extend(functions[:30])

                routes = re.findall(
                    r"""(?:app|router)\.(?:get|post|put|delete|patch)\s*\(\s*['"]([^'"]+)""",
                    content,
                    re.I
                )

                result["routes"].extend(routes[:30])

            # Detect dependencies in every project folder
            if filename == "package.json":

                try:
                    with open(path, "r", encoding="utf-8") as file:
                        data = json.load(file)

                    dependencies = data.get("dependencies", {})
                    dev_dependencies = data.get("devDependencies", {})

                    result["dependencies"].update(dependencies.keys())
                    result["dependencies"].update(dev_dependencies.keys())

                except (json.JSONDecodeError, OSError):
                    pass

            elif filename == "requirements.txt":

                try:
                    with open(path, "r", encoding="utf-8") as file:
                        for line in file:

                            line = line.strip()

                            if line and not line.startswith("#"):

                                dependency = re.split(
                                    r"[<>=!~;\[]",
                                    line
                                )[0].strip()

                                if dependency:
                                    result["dependencies"].add(dependency)

                except OSError:
                    pass

    # Convert sets and counters for easier use
    result["languages"] = dict(result["languages"])
    result["frameworks"] = sorted(result["frameworks"])
    result["features"] = sorted(result["features"])
    result["roles"] = sorted(result["roles"])
    result["dependencies"] = sorted(result["dependencies"])

    return result
