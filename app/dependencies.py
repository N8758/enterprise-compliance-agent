"""
Application-level FastAPI dependencies.

This file contains dependencies that are shared across
different API routes.

Authentication-specific dependencies are kept in:

    app/auth/dependencies.py

This file is for application-wide dependencies such as:

- Database session
- Current application configuration
- Service access
- Request metadata
"""

from collections.abc import Generator
from typing import Any

from fastapi import Depends, HTTPException, status

from app.config import get_settings
from app.db.session import get_db


# ============================================================
# SETTINGS
# ============================================================

def get_app_settings():
    """
    Return application settings.

    Using a dependency makes it easy to override settings
    during testing.
    """

    return get_settings()


# ============================================================
# DATABASE
# ============================================================

def get_database_session():
    """
    Provide a database session to FastAPI routes.

    Example:

        @router.get("/example")
        def example(
            db=Depends(get_database_session)
        ):
            ...
    """

    db = None

    try:

        db = get_db()

        yield db

    finally:

        if db is not None:

            try:

                if hasattr(
                    db,
                    "close",
                ):

                    db.close()

            except Exception:
                # Do not hide the original request exception
                # because of a cleanup failure.
                pass


# ============================================================
# DATABASE HEALTH DEPENDENCY
# ============================================================

def require_database(
    db=Depends(
        get_database_session
    ),
):
    """
    Dependency that verifies a database session exists.

    This is useful for routes that cannot operate without
    PostgreSQL.
    """

    if db is None:

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Database service is currently unavailable."
            ),
        )

    return db


# ============================================================
# REQUEST CONTEXT
# ============================================================

def get_request_context(
    settings=Depends(
        get_app_settings
    ),
) -> dict[str, Any]:
    """
    Return basic application context.

    Useful for services that need environment information.
    """

    return {
        "app_name": getattr(
            settings,
            "app_name",
            "enterprise-compliance-agent",
        ),
        "environment": getattr(
            settings,
            "environment",
            "development",
        ),
        "version": getattr(
            settings,
            "app_version",
            "1.0.0",
        ),
    }


# ============================================================
# PAGINATION
# ============================================================

def get_pagination(
    page: int = 1,
    page_size: int = 20,
) -> dict[str, int]:
    """
    Normalize pagination values.

    This helper is intentionally simple. Individual route
    Query parameters can still provide stricter validation.
    """

    page = max(
        1,
        int(page),
    )

    page_size = max(
        1,
        min(
            int(page_size),
            100,
        ),
    )

    offset = (
        page - 1
    ) * page_size

    return {
        "page": page,
        "page_size": page_size,
        "offset": offset,
        "limit": page_size,
    }


# ============================================================
# SERVICE AVAILABILITY
# ============================================================

def require_service(
    service: Any,
):
    """
    Generic dependency helper for service availability.

    Example:

        service = require_service(
            get_query_service()
        )
    """

    if service is None:

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Required application service is unavailable."
            ),
        )

    return service