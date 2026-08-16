"""
Role-Based Access Control (RBAC).

Roles:
    USER
    ANALYST
    REVIEWER
    ADMIN

Permissions are intentionally explicit so the enterprise
compliance agent can control access to:

- Document ingestion
- Document querying
- Audit logs
- Compliance tickets
- User administration
"""

from typing import Iterable


# ============================================================
# ROLES
# ============================================================

ROLE_USER = "USER"
ROLE_ANALYST = "ANALYST"
ROLE_REVIEWER = "REVIEWER"
ROLE_ADMIN = "ADMIN"


VALID_ROLES = {
    ROLE_USER,
    ROLE_ANALYST,
    ROLE_REVIEWER,
    ROLE_ADMIN,
}


# ============================================================
# PERMISSIONS
# ============================================================

PERMISSION_QUERY = "query:execute"

PERMISSION_DOCUMENT_READ = "document:read"
PERMISSION_DOCUMENT_UPLOAD = "document:upload"
PERMISSION_DOCUMENT_DELETE = "document:delete"

PERMISSION_AUDIT_READ = "audit:read"

PERMISSION_TICKET_READ = "ticket:read"
PERMISSION_TICKET_CREATE = "ticket:create"
PERMISSION_TICKET_UPDATE = "ticket:update"
PERMISSION_TICKET_ASSIGN = "ticket:assign"
PERMISSION_TICKET_RESOLVE = "ticket:resolve"

PERMISSION_USER_READ = "user:read"
PERMISSION_USER_CREATE = "user:create"
PERMISSION_USER_UPDATE = "user:update"
PERMISSION_USER_DELETE = "user:delete"


# ============================================================
# ROLE → PERMISSIONS
# ============================================================

ROLE_PERMISSIONS: dict[str, set[str]] = {

    # --------------------------------------------------------
    # Normal enterprise user
    # --------------------------------------------------------

    ROLE_USER: {
        PERMISSION_QUERY,
        PERMISSION_DOCUMENT_READ,
    },

    # --------------------------------------------------------
    # Analyst
    # --------------------------------------------------------

    ROLE_ANALYST: {
        PERMISSION_QUERY,

        PERMISSION_DOCUMENT_READ,
        PERMISSION_DOCUMENT_UPLOAD,

        PERMISSION_TICKET_READ,
        PERMISSION_TICKET_CREATE,
    },

    # --------------------------------------------------------
    # Compliance reviewer
    # --------------------------------------------------------

    ROLE_REVIEWER: {
        PERMISSION_QUERY,

        PERMISSION_DOCUMENT_READ,
        PERMISSION_DOCUMENT_UPLOAD,

        PERMISSION_AUDIT_READ,

        PERMISSION_TICKET_READ,
        PERMISSION_TICKET_CREATE,
        PERMISSION_TICKET_UPDATE,
        PERMISSION_TICKET_ASSIGN,
        PERMISSION_TICKET_RESOLVE,
    },

    # --------------------------------------------------------
    # Administrator
    # --------------------------------------------------------

    ROLE_ADMIN: {
        PERMISSION_QUERY,

        PERMISSION_DOCUMENT_READ,
        PERMISSION_DOCUMENT_UPLOAD,
        PERMISSION_DOCUMENT_DELETE,

        PERMISSION_AUDIT_READ,

        PERMISSION_TICKET_READ,
        PERMISSION_TICKET_CREATE,
        PERMISSION_TICKET_UPDATE,
        PERMISSION_TICKET_ASSIGN,
        PERMISSION_TICKET_RESOLVE,

        PERMISSION_USER_READ,
        PERMISSION_USER_CREATE,
        PERMISSION_USER_UPDATE,
        PERMISSION_USER_DELETE,
    },
}


# ============================================================
# ROLE NORMALIZATION
# ============================================================

def normalize_role(
    role: str,
) -> str:
    """
    Normalize an RBAC role.

    Example:
        "admin" → "ADMIN"
    """

    if not role:
        raise ValueError(
            "Role is required."
        )

    normalized = str(
        role
    ).strip().upper()

    if normalized not in VALID_ROLES:
        raise ValueError(
            f"Invalid role: {role}"
        )

    return normalized


# ============================================================
# GET ROLE PERMISSIONS
# ============================================================

def get_permissions_for_role(
    role: str,
) -> set[str]:
    """
    Return all permissions assigned to a role.
    """

    role = normalize_role(
        role
    )

    return set(
        ROLE_PERMISSIONS.get(
            role,
            set(),
        )
    )


# ============================================================
# CHECK PERMISSION
# ============================================================

def has_permission(
    role: str,
    permission: str,
) -> bool:
    """
    Check whether a role has a specific permission.
    """

    if not permission:
        return False

    role = normalize_role(
        role
    )

    permission = str(
        permission
    ).strip().lower()

    permissions = {
        item.lower()
        for item in get_permissions_for_role(
            role
        )
    }

    return (
        permission
        in permissions
    )


# ============================================================
# CHECK MULTIPLE PERMISSIONS
# ============================================================

def has_any_permission(
    role: str,
    permissions: Iterable[str],
) -> bool:
    """
    Return True if the role has at least one
    of the requested permissions.
    """

    role = normalize_role(
        role
    )

    for permission in permissions:

        if has_permission(
            role,
            permission,
        ):
            return True

    return False


def has_all_permissions(
    role: str,
    permissions: Iterable[str],
) -> bool:
    """
    Return True only when the role has every
    requested permission.
    """

    role = normalize_role(
        role
    )

    for permission in permissions:

        if not has_permission(
            role,
            permission,
        ):
            return False

    return True


# ============================================================
# CHECK ROLE
# ============================================================

def has_role(
    user_role: str,
    required_role: str,
) -> bool:
    """
    Check whether two roles are the same.
    """

    try:

        user_role = normalize_role(
            user_role
        )

        required_role = normalize_role(
            required_role
        )

    except ValueError:
        return False

    return (
        user_role
        == required_role
    )


# ============================================================
# ADMIN CHECK
# ============================================================

def is_admin(
    role: str,
) -> bool:
    """
    Return True when role is ADMIN.
    """

    try:

        return (
            normalize_role(
                role
            )
            == ROLE_ADMIN
        )

    except ValueError:

        return False


# ============================================================
# REVIEWER CHECK
# ============================================================

def is_reviewer(
    role: str,
) -> bool:
    """
    Return True for REVIEWER or ADMIN.
    """

    try:

        role = normalize_role(
            role
        )

    except ValueError:

        return False

    return role in {
        ROLE_REVIEWER,
        ROLE_ADMIN,
    }


# ============================================================
# QUERY ACCESS
# ============================================================

def can_query(
    role: str,
) -> bool:
    """
    Check whether user can execute RAG queries.
    """

    return has_permission(
        role,
        PERMISSION_QUERY,
    )


# ============================================================
# DOCUMENT ACCESS
# ============================================================

def can_read_documents(
    role: str,
) -> bool:
    """
    Check document-read permission.
    """

    return has_permission(
        role,
        PERMISSION_DOCUMENT_READ,
    )


def can_upload_documents(
    role: str,
) -> bool:
    """
    Check document-upload permission.
    """

    return has_permission(
        role,
        PERMISSION_DOCUMENT_UPLOAD,
    )


def can_delete_documents(
    role: str,
) -> bool:
    """
    Check document-delete permission.
    """

    return has_permission(
        role,
        PERMISSION_DOCUMENT_DELETE,
    )


# ============================================================
# AUDIT ACCESS
# ============================================================

def can_read_audit_logs(
    role: str,
) -> bool:
    """
    Check audit-log access.
    """

    return has_permission(
        role,
        PERMISSION_AUDIT_READ,
    )


# ============================================================
# TICKET ACCESS
# ============================================================

def can_read_tickets(
    role: str,
) -> bool:
    """
    Check ticket-read permission.
    """

    return has_permission(
        role,
        PERMISSION_TICKET_READ,
    )


def can_create_tickets(
    role: str,
) -> bool:
    """
    Check ticket-create permission.
    """

    return has_permission(
        role,
        PERMISSION_TICKET_CREATE,
    )


def can_update_tickets(
    role: str,
) -> bool:
    """
    Check ticket-update permission.
    """

    return has_permission(
        role,
        PERMISSION_TICKET_UPDATE,
    )


def can_assign_tickets(
    role: str,
) -> bool:
    """
    Check ticket-assignment permission.
    """

    return has_permission(
        role,
        PERMISSION_TICKET_ASSIGN,
    )


def can_resolve_tickets(
    role: str,
) -> bool:
    """
    Check ticket-resolution permission.
    """

    return has_permission(
        role,
        PERMISSION_TICKET_RESOLVE,
    )


# ============================================================
# USER MANAGEMENT
# ============================================================

def can_manage_users(
    role: str,
) -> bool:
    """
    Check whether user can manage other users.
    """

    return has_permission(
        role,
        PERMISSION_USER_UPDATE,
    )


def can_create_users(
    role: str,
) -> bool:
    """
    Check whether user can create users.
    """

    return has_permission(
        role,
        PERMISSION_USER_CREATE,
    )


# ============================================================
# REQUIRE PERMISSION
# ============================================================

def require_permission(
    role: str,
    permission: str,
) -> None:
    """
    Raise PermissionError when the role does not
    have the requested permission.
    """

    if not has_permission(
        role,
        permission,
    ):

        raise PermissionError(
            "You do not have permission to perform "
            f"this action: {permission}"
        )


# ============================================================
# REQUIRE ROLE
# ============================================================

def require_role(
    user_role: str,
    required_role: str,
) -> None:
    """
    Raise PermissionError when the role does not match.
    """

    if not has_role(
        user_role,
        required_role,
    ):

        raise PermissionError(
            f"Role '{required_role}' is required."
        )