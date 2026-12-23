
import os
import ast

from intelligence.analyzer import IGNORE_DIRS


def analyze_relationships(folder):

    relationships = []

    for root, dirs, files in os.walk(folder):

        dirs[:] = [
            d for d in dirs if d not in IGNORE_DIRS
        ]

        for filename in files:

            if not filename.endswith(".py"):
                continue

            path = os.path.join(root, filename)

            try:
                with open(
                    path,
                    "r",
                    encoding="utf-8",
                    errors="ignore"
                ) as file:
                    source = file.read()

                tree = ast.parse(source)

            except (OSError, SyntaxError):
                continue

            for node in ast.walk(tree):

                if not isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    continue

                calls = []

                for child in ast.walk(node):

                    if isinstance(child, ast.Call):

                        if isinstance(child.func, ast.Name):
                            call_name = child.func.id

                        elif isinstance(child.func, ast.Attribute):
                            call_name = child.func.attr

                        else:
                            continue

                        if call_name not in calls:
                            calls.append(call_name)

                relationships.append({
                    "file": os.path.relpath(path, folder),
                    "function": node.name,
                    "line": node.lineno,
                    "calls": calls
                })

    return relationships
