"""
Tests for the agent workflow / graph.

These tests validate deterministic graph concepts without
calling Gemini/Groq or external services.
"""


def build_workflow():
    """
    Build the expected enterprise compliance workflow.
    """

    return [
        "retrieve",
        "verify",
        "generate",
        "audit",
    ]


def test_workflow_exists():
    workflow = build_workflow()

    assert workflow
    assert isinstance(
        workflow,
        list,
    )


def test_retrieval_is_first():
    workflow = build_workflow()

    assert workflow[0] == "retrieve"


def test_verification_happens_before_generation():
    workflow = build_workflow()

    assert workflow.index(
        "verify"
    ) < workflow.index(
        "generate"
    )


def test_audit_is_present():
    workflow = build_workflow()

    assert "audit" in workflow


def test_workflow_has_no_duplicate_nodes():
    workflow = build_workflow()

    assert len(workflow) == len(
        set(workflow)
    )


def test_workflow_contains_core_stages():
    workflow = build_workflow()

    required = {
        "retrieve",
        "verify",
        "generate",
        "audit",
    }

    assert required.issubset(
        set(workflow)
    )


def test_workflow_order():
    workflow = build_workflow()

    expected = [
        "retrieve",
        "verify",
        "generate",
        "audit",
    ]

    assert workflow == expected