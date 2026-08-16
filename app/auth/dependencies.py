"""
Authentication and authorization dependencies.

Responsibilities:
- Extract JWT token from Authorization header.
- Decode and validate JWT.
- Load the authenticated user from PostgreSQL.
- Verify that the user is active.
- Provide role-based access control.
- Provide permission-based access control.

Used by:
    FastAPI routes
"""

from collections.abc import Callable
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.jwt import decode_access_token
from app.db.repositories.user_repository import UserRepository
from app.db.session import get_db


# ============================================================
# HTTP BEARER AUTHENTICATION
# ============================================================

security = HTTPBearer(
    auto_error=False,
)


# ============================================================
# ROLE / PERMISSION DEFINITIONS
# ============================================================

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "admin": {
        "document:upload",
        "document:read",
        "document:delete",
        "document:update",
        "query:execute",
        "audit:read",
        "audit:create",
        "ticket:create",
        "ticket:read",
        "ticket:update",
        "ticket:delete",
        "user:read",
        "user:create",
        "user:update",
        "user:delete",
    },
    "analyst": {
        "document:upload",
        "document:read",
        "document:update",
        "query:execute",
        "audit:read",
        "ticket:create",
        "ticket:read",
        "ticket:update",
    },
    "reviewer": {
        "document:read",
        "query:execute",
        "audit:read",
        "ticket:read",
        "ticket:update",
    },
}


# ============================================================
# DATABASE REPOSITORY DEPENDENCY
# ============================================================

def get_user_repository(
    db: Session = Depends(get_db),
) -> UserRepository:
    """
    Create a UserRepository using the current database session.

    IMPORTANT:
    UserRepository requires a Session in its constructor.
    """

    return UserRepository(db)


# ============================================================
# LOAD USER BY ID
# ============================================================

def _find_user_by_id(
    user_id: str,
    repository: UserRepository,
) -> Any | None:
    """
    Find a user using the repository.
    """

    return repository.get_by_id(user_id)


# ============================================================
# CURRENT USER
# ============================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        security
    ),
    repository: UserRepository = Depends(
        get_user_repository
    ),
) -> Any:
    """
    Return the currently authenticated user.

    Expected header:

        Authorization: Bearer <JWT>
    """

    # --------------------------------------------------------
    # Authorization header check
    # --------------------------------------------------------

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials are required.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    # --------------------------------------------------------
    # Validate scheme
    # --------------------------------------------------------

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    token = credentials.credentials

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is required.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    # --------------------------------------------------------
    # Decode JWT
    # --------------------------------------------------------

    try:
        payload = decode_access_token(token)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={
                "WWW-Authenticate": "Bearer"
            },
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        ) from exc

    # --------------------------------------------------------
    # Extract user ID
    # --------------------------------------------------------

    user_id = payload.get("sub")

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token does not contain a user ID.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    # --------------------------------------------------------
    # Load user from database
    # --------------------------------------------------------

    try:
        user = _find_user_by_id(
            str(user_id),
            repository,
        )

    except Exception as exc:
        # Keep the real exception in server logs.
        print(
            "Unable to load authenticated user:"
        )
        print(
            f"{type(exc).__name__}: {exc}"
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to load authenticated user.",
        ) from exc

    # --------------------------------------------------------
    # User not found
    # --------------------------------------------------------

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user was not found.",
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    # --------------------------------------------------------
    # Active user check
    # --------------------------------------------------------

    if not getattr(
        user,
        "is_active",
        False,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive.",
        )

    return user


# ============================================================
# OPTIONAL USER
# ============================================================

def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        security
    ),
    repository: UserRepository = Depends(
        get_user_repository
    ),
) -> Any | None:
    """
    Return the current user when a valid token exists.

    Returns None when no authentication is supplied.
    """

    if credentials is None:
        return None

    if credentials.scheme.lower() != "bearer":
        return None

    token = credentials.credentials

    if not token:
        return None

    try:
        payload = decode_access_token(token)

    except Exception:
        return None

    user_id = payload.get("sub")

    if not user_id:
        return None

    try:
        user = _find_user_by_id(
            str(user_id),
            repository,
        )

    except Exception:
        return None

    if user is None:
        return None

    if not getattr(
        user,
        "is_active",
        False,
    ):
        return None

    return user


# ============================================================
# CURRENT USER ROLE
# ============================================================

def get_current_user_role(
    current_user: Any = Depends(
        get_current_user
    ),
) -> str:
    """
    Return the current user's normalized role.
    """

    role = getattr(
        current_user,
        "role",
        None,
    )

    if not role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User role is not configured.",
        )

    return str(
        role
    ).strip().lower()


# ============================================================
# ROLE CHECK
# ============================================================

def require_role(
    *allowed_roles: str,
) -> Callable:
    """
    Require the authenticated user to have one
    of the specified roles.

    Example:

        Depends(
            require_role(
                "admin",
                "reviewer",
            )
        )
    """

    normalized_roles = {
        str(role).strip().lower()
        for role in allowed_roles
    }

    if not normalized_roles:
        raise ValueError(
            "At least one role is required."
        )

    def role_dependency(
        current_user: Any = Depends(
            get_current_user
        ),
    ) -> Any:

        role = getattr(
            current_user,
            "role",
            None,
        )

        if not role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User role is not configured.",
            )

        normalized_role = str(
            role
        ).strip().lower()

        if normalized_role not in normalized_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Insufficient role permissions. "
                    f"Required role: "
                    f"{', '.join(sorted(normalized_roles))}."
                ),
            )

        return current_user

    return role_dependency


# ============================================================
# PERMISSION CHECK
# ============================================================

def require_permission(
    permission: str,
) -> Callable:
    """
    Require the authenticated user to have
    a specific permission.

    Example:

        Depends(
            require_permission(
                "document:upload"
            )
        )
    """

    normalized_permission = (
        str(permission)
        .strip()
        .lower()
    )

    if not normalized_permission:
        raise ValueError(
            "Permission cannot be empty."
        )

    def permission_dependency(
        current_user: Any = Depends(
            get_current_user
        ),
    ) -> Any:

        role = getattr(
            current_user,
            "role",
            None,
        )

        if not role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User role is not configured.",
            )

        normalized_role = str(
            role
        ).strip().lower()

        permissions = ROLE_PERMISSIONS.get(
            normalized_role,
            set(),
        )

        if normalized_permission not in permissions:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Permission denied: "
                    f"{normalized_permission}"
                ),
            )

        return current_user

    return permission_dependency


# ============================================================
# ADMIN ONLY
# ============================================================

def require_admin(
    current_user: Any = Depends(
        get_current_user
    ),
) -> Any:
    """
    Require administrator role.
    """

    role = str(
        getattr(
            current_user,
            "role",
            "",
        )
    ).strip().lower()

    if role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required.",
        )

    return current_user


# ============================================================
# ANALYST OR ABOVE
# ============================================================

def require_analyst_or_above(
    current_user: Any = Depends(
        get_current_user
    ),
) -> Any:
    """
    Allow analyst, reviewer, or admin users.
    """

    role = str(
        getattr(
            current_user,
            "role",
            "",
        )
    ).strip().lower()

    allowed_roles = {
        "admin",
        "analyst",
        "reviewer",
    }

    if role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions.",
        )

    return current_user


# ============================================================
# REVIEWER OR ADMIN
# ============================================================

def require_reviewer_or_admin(
    current_user: Any = Depends(
        get_current_user
    ),
) -> Any:
    """
    Allow reviewer or administrator.
    """

    role = str(
        getattr(
            current_user,
            "role",
            "",
        )
    ).strip().lower()

    allowed_roles = {
        "admin",
        "reviewer",
    }

    if role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reviewer or administrator access required.",
        )

    return current_user