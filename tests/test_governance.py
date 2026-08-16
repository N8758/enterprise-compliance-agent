"""
Governance and role-separation tests.

Expected responsibility model:

ADMIN
    Platform administration, users, governance configuration.

ANALYST
    Analyze documents, queries, compliance findings and
    prepare cases for review.

REVIEWER
    Perform human compliance review and make final review/
    resolution decisions.
"""


ROLES = {
    "admin",
    "analyst",
    "reviewer",
}


ROLE_PERMISSIONS = {
    "admin": {
        "dashboard.view",
        "documents.view",
        "documents.upload",
        "audit.view",
        "tickets.view",
        "tickets.create",
        "tickets.assign",
        "tickets.resolve",
        "users.manage",
        "governance.manage",
    },
    "analyst": {
        "dashboard.view",
        "documents.view",
        "documents.upload",
        "audit.view",
        "tickets.view",
        "tickets.create",
    },
    "reviewer": {
        "dashboard.view",
        "documents.view",
        "audit.view",
        "tickets.view",
        "tickets.review",
        "tickets.resolve",
    },
}


def has_permission(
    role: str,
    permission: str,
) -> bool:

    return permission in ROLE_PERMISSIONS.get(
        role,
        set(),
    )


def test_supported_roles():
    assert ROLES == {
        "admin",
        "analyst",
        "reviewer",
    }


def test_admin_has_governance_access():
    assert has_permission(
        "admin",
        "governance.manage",
    ) is True


def test_admin_can_manage_users():
    assert has_permission(
        "admin",
        "users.manage",
    ) is True


def test_analyst_can_view_documents():
    assert has_permission(
        "analyst",
        "documents.view",
    ) is True


def test_analyst_can_upload_documents():
    assert has_permission(
        "analyst",
        "documents.upload",
    ) is True


def test_analyst_can_create_ticket():
    assert has_permission(
        "analyst",
        "tickets.create",
    ) is True


def test_analyst_cannot_resolve_ticket():
    """
    Analyst prepares/raises cases.

    Final resolution belongs to the reviewer.
    """

    assert has_permission(
        "analyst",
        "tickets.resolve",
    ) is False


def test_reviewer_can_review_ticket():
    assert has_permission(
        "reviewer",
        "tickets.review",
    ) is True


def test_reviewer_can_resolve_ticket():
    assert has_permission(
        "reviewer",
        "tickets.resolve",
    ) is True


def test_reviewer_cannot_manage_users():
    assert has_permission(
        "reviewer",
        "users.manage",
    ) is False


def test_reviewer_cannot_change_governance():
    assert has_permission(
        "reviewer",
        "governance.manage",
    ) is False


def test_analyst_cannot_change_governance():
    assert has_permission(
        "analyst",
        "governance.manage",
    ) is False


def test_unknown_role_has_no_permissions():
    assert has_permission(
        "unknown",
        "tickets.resolve",
    ) is False


def test_unknown_permission_denied():
    assert has_permission(
        "analyst",
        "system.destroy",
    ) is False


def test_role_permissions_are_sets():
    for role in ROLES:

        assert isinstance(
            ROLE_PERMISSIONS[role],
            set,
        )


def test_role_separation():
    """
    Important governance rule:

    Analyst and reviewer are intentionally NOT the same role.

    Analyst -> prepares/raises cases.
    Reviewer -> performs human review/resolution.
    """

    assert has_permission(
        "analyst",
        "tickets.create",
    )

    assert not has_permission(
        "analyst",
        "tickets.resolve",
    )

    assert has_permission(
        "reviewer",
        "tickets.review",
    )

    assert has_permission(
        "reviewer",
        "tickets.resolve",
    )