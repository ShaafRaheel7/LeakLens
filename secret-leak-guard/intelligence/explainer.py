
def generate_explanation(analysis):

    features = analysis.get("features", [])
    roles = analysis.get("roles", [])
    frameworks = analysis.get("frameworks", [])
    dependencies = analysis.get("dependencies", [])
    routes = analysis.get("routes", [])

    # Application purpose
    if "interviews" in features:
        purpose = (
            "This application is designed to help candidates "
            "practice and prepare for interviews."
        )

    elif "education" in features:
        purpose = (
            "This application is designed to support "
            "educational activities and learning."
        )

    elif "payments" in features:
        purpose = (
            "This application provides payment-related functionality."
        )

    elif "messaging" in features:
        purpose = (
            "This application provides messaging or communication features."
        )

    else:
        purpose = (
            "The application's exact purpose could not be determined "
            "from the detected source-code patterns."
        )

    # User description
    if "Candidate" in roles:
        users = "Candidates who want to practice or prepare for interviews."

    elif "Student" in roles and "Teacher" in roles:
        users = "Students and teachers."

    elif "Student" in roles:
        users = "Students."

    elif "User" in roles:
        users = "General application users."

    else:
        users = "The intended users could not be clearly identified."

    # Main features
    feature_descriptions = {
        "authentication": "User authentication",
        "database": "Database integration",
        "file_upload": "File uploading",
        "payments": "Payment processing",
        "ai_features": "AI or machine-learning related functionality",
        "messaging": "Messaging or communication",
        "education": "Educational functionality",
        "interviews": "Interview management or practice"
    }

    detected_features = [
        feature_descriptions[feature]
        for feature in features
        if feature in feature_descriptions
    ]

    # Technology stack
    technologies = frameworks + dependencies

    # Workflow
    workflow = []

    if routes:
        workflow.append(
            "The application exposes API endpoints "
            "for handling client requests."
        )

    if "interviews" in features:
        workflow.extend([
            "A candidate starts an interview session.",
            "The application processes interview answers.",
            "The session can be completed and its results reviewed."
        ])

    if "ai_features" in features:
        workflow.append(
            "AI or machine-learning related components "
            "are detected in the source code."
        )

    if "database" in features:
        workflow.append(
            "Database-related functionality is present."
        )

    if not workflow:
        workflow.append(
            "The exact application workflow requires further code analysis."
        )

    return {
        "purpose": purpose,
        "intended_users": users,
        "main_features": detected_features,
        "technologies": sorted(set(technologies)),
        "workflow": workflow,
        "api_routes": routes
    }
