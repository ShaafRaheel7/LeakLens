
import streamlit as st
import pandas as pd


# -----------------------------
# Helper Functions
# -----------------------------

def normalize_list(value):
    """Convert values into a consistent list format."""

    if value is None:
        return []

    if isinstance(value, str):
        return [value] if value.strip() else []

    if isinstance(value, dict):
        return list(value.keys())

    if isinstance(value, (list, tuple, set)):
        return list(value)

    return [str(value)]


def display_list(items, empty_message="Nothing detected."):
    items = normalize_list(items)

    if items:
        for item in items:
            st.markdown(f"- {item}")
    else:
        st.info(empty_message)


# -----------------------------
# Page Setup
# -----------------------------

st.title("Repository Intelligence")
st.caption(
    "Understand the purpose, technologies, structure, "
    "and workflow of your repository."
)

st.divider()


# -----------------------------
# Load Repository Data
# -----------------------------

repo_summary = st.session_state.get("repo_summary")
repo_info = st.session_state.get("repo_info")
intelligence = st.session_state.get("repo_intelligence")
intelligence_error = st.session_state.get("intelligence_error")

if not repo_summary:
    st.info("Please scan a GitHub repository first.")
    st.stop()

if not intelligence:
    st.warning("Repository intelligence is not available.")

    if intelligence_error:
        st.error(f"Analysis error: {intelligence_error}")

    st.stop()


analysis = intelligence.get("analysis", {})
explanation = intelligence.get("explanation", {})

relationships = normalize_list(
    intelligence.get("relationships", [])
)

workflow = normalize_list(
    intelligence.get("workflow", [])
)


# -----------------------------
# Repository Overview
# -----------------------------

repo_name = (
    repo_info.get("name", "Repository")
    if repo_info else "Repository"
)

repo_url = repo_info.get("url", "") if repo_info else ""

st.header(f"📁 {repo_name}")

if repo_url:
    st.markdown(f"[Open GitHub Repository]({repo_url})")

st.divider()


# -----------------------------
# Project Purpose
# -----------------------------

st.subheader("🎯 Project Purpose")

purpose = explanation.get(
    "purpose",
    "Project purpose could not be determined."
)

st.write(purpose)


# -----------------------------
# Intended Users
# -----------------------------

st.subheader("👥 Intended Users")

users = explanation.get("intended_users", [])

display_list(
    users,
    "No intended users detected."
)


# -----------------------------
# Main Features
# -----------------------------

st.subheader("⚙️ Main Features")

features = explanation.get("main_features", [])

display_list(
    features,
    "No major features detected."
)


st.divider()


# -----------------------------
# Technology Stack
# -----------------------------

st.header("💻 Technology Stack")

languages = analysis.get("languages", {})
frameworks = normalize_list(analysis.get("frameworks", []))
dependencies = normalize_list(analysis.get("dependencies", []))

if not isinstance(languages, dict):
    languages = {}

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Languages", len(languages))

with col2:
    st.metric("Frameworks", len(frameworks))

with col3:
    st.metric("Dependencies", len(dependencies))


# Programming Languages

st.subheader("Programming Languages")

if languages:
    language_data = [
        {"Language": name, "Files Detected": count}
        for name, count in languages.items()
    ]

    st.dataframe(
        pd.DataFrame(language_data),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No programming languages detected.")


# Frameworks

st.subheader("Frameworks and Technologies")

display_list(
    frameworks,
    "No frameworks or technologies detected."
)


# Dependencies

st.subheader("Project Dependencies")

if dependencies:
    with st.expander(
        f"View all {len(dependencies)} dependencies",
        expanded=False
    ):
        for dependency in dependencies:
            st.write(f"• {dependency}")
else:
    st.info("No dependencies detected.")


st.divider()


# -----------------------------
# API Routes
# -----------------------------

st.header("🌐 API Routes")

routes = normalize_list(analysis.get("routes", []))

if routes:

    st.metric("Total Routes Detected", len(routes))

    with st.expander("View API Routes", expanded=False):

        for index, route in enumerate(routes, start=1):
            st.code(f"{index}. {route}", language=None)

else:
    st.info("No API routes detected.")


st.divider()


# -----------------------------
# Application Workflow
# -----------------------------

st.header("🔄 Application Workflow")

if workflow:

    for index, step in enumerate(workflow, start=1):

        if not isinstance(step, dict):
            continue

        function_name = step.get("function", "Unknown Function")

        with st.expander(
            f"Step {index}: {function_name}",
            expanded=(index == 1)
        ):

            st.write(
                step.get(
                    "description",
                    "No description available."
                )
            )

            st.write(f"**File:** {step.get('file', 'Unknown')}")
            st.write(f"**Line:** {step.get('line', 'Unknown')}")

            calls = normalize_list(step.get("calls", []))

            if calls:
                st.write("**Functions Called:**")
                st.write(", ".join(calls))

else:
    st.info("No application workflow detected.")


st.divider()


# -----------------------------
# Function Relationships
# -----------------------------

st.header("🔗 Function Relationships")

if relationships:

    relationship_data = []

    for item in relationships:

        if not isinstance(item, dict):
            continue

        relationship_data.append({
            "Function": item.get("function", ""),
            "File": item.get("file", ""),
            "Line": item.get("line", ""),
            "Calls": ", ".join(
                normalize_list(item.get("calls", []))
            )
        })

    if relationship_data:
        st.dataframe(
            pd.DataFrame(relationship_data),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No function relationships detected.")

else:
    st.info(
        "No function relationships were detected "
        "in the supported source files."
    )


st.divider()


# -----------------------------
# Repository Statistics
# -----------------------------

st.header("📊 Repository Statistics")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Total Files",
        len(repo_summary.get("files", []))
    )

with col2:
    st.metric(
        "Total Folders",
        len(repo_summary.get("folders", []))
    )

with col3:
    st.metric(
        "Files Analyzed",
        analysis.get("files_analyzed", 0)
    )


# -----------------------------
# Project Files
# -----------------------------

st.header("📂 Project Structure")

files = repo_summary.get("files", [])

with st.expander(
    f"Explore {len(files)} Project Files",
    expanded=False
):

    if files:
        for file in files:
            st.text(f"📄 {file}")
    else:
        st.info("No project files found.")
