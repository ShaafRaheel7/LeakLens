
from intelligence.analyzer import analyze_repository
from intelligence.relationships import analyze_relationships
from intelligence.workflow import generate_workflow
from intelligence.explainer import generate_explanation


def understand_repository(folder):

    print("Running repository analysis...")

    analysis = analyze_repository(folder)

    print("Detecting function relationships...")

    relationships = analyze_relationships(folder)

    print("Generating application workflow...")

    workflow = generate_workflow(relationships)

    print("Generating repository explanation...")

    explanation = generate_explanation(analysis)

    return {
        "analysis": analysis,
        "relationships": relationships,
        "explanation": explanation,
        "workflow": workflow
    }
