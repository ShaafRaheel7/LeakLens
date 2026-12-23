
def generate_workflow(relationships):

    workflow = []

    important_functions = {
        "health": "Checks whether the backend service is running.",
        "create_interview": "Creates a new interview session.",
        "answer": "Processes a candidate's interview answer.",
        "complete": "Completes an interview session and prepares its results.",
        "get_session": "Retrieves an existing interview session.",
        "chat_json": "Handles AI-related request and response processing.",
        "fetch_readme": "Retrieves project README information.",
        "current_payload": "Builds the current interview context.",
        "clamp": "Keeps numerical values within defined limits."
    }

    for item in relationships:

        function_name = item["function"]

        if function_name in important_functions:

            workflow.append({
                "function": function_name,
                "description": important_functions[function_name],
                "file": item["file"],
                "line": item["line"],
                "calls": item["calls"]
            })

    return workflow
