"""Report generation tools for structured output from the agent."""

from langchain_core.tools import tool


@tool
def generate_report(
    summary: str,
    changes_made: list[str],
    tests_passed: bool,
    test_output: str = "",
    recommendations: list[str] | None = None,
) -> dict:
    """Generate a structured report of the agent's work.

    Args:
        summary: Brief summary of what was done.
        changes_made: List of file changes (e.g. 'Modified models/schema.yml').
        tests_passed: Whether dbt tests passed after changes.
        test_output: Raw output from dbt test/build.
        recommendations: Optional follow-up recommendations.

    Returns:
        Structured report dictionary.
    """
    return {
        "summary": summary,
        "changes_made": changes_made,
        "tests_passed": tests_passed,
        "test_output": test_output,
        "recommendations": recommendations or [],
    }


report_tools = [generate_report]
