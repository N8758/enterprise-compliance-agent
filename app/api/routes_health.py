"""
Application health and readiness API routes.

Endpoints:

GET /health
GET /health/live
GET /health/ready

Checks:
- Application process
- PostgreSQL database
- FAISS vector store
- LLM configuration
"""

import os
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.db.session import engine


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    tags=["Health"],
)


# ============================================================
# SERVICE INFORMATION
# ============================================================

SERVICE_NAME = os.getenv(
    "APP_NAME",
    "Enterprise Compliance Agent",
)

APP_VERSION = os.getenv(
    "APP_VERSION",
    "1.0.0",
)

ENVIRONMENT = os.getenv(
    "ENVIRONMENT",
    "development",
)


# ============================================================
# BASIC HEALTH
# ============================================================

@router.get(
    "/health",
)
def health_check():
    """
    Basic health check.

    Does not check external dependencies.
    """

    return {
        "status": "healthy",
        "service": SERVICE_NAME,
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
    }


# ============================================================
# LIVENESS
# ============================================================

@router.get(
    "/health/live",
)
def liveness_check():
    """
    Liveness check.

    Confirms that the application process is running.
    """

    return {
        "status": "alive",
        "service": SERVICE_NAME,
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
    }


# ============================================================
# READINESS
# ============================================================

@router.get(
    "/health/ready",
    response_model=None,
)
def readiness_check():
    """
    Readiness check.

    Checks:

    1. PostgreSQL
    2. FAISS
    3. LLM configuration

    PostgreSQL and FAISS must be healthy for the
    application to report ready.

    LLM configuration is reported but does not make
    the application unavailable.
    """

    checks: dict[str, Any] = {}

    overall_healthy = True

    # --------------------------------------------------------
    # DATABASE
    # --------------------------------------------------------

    database_result = _check_database()

    checks["database"] = database_result

    if database_result.get("status") != "healthy":
        overall_healthy = False

    # --------------------------------------------------------
    # FAISS
    # --------------------------------------------------------

    vector_store_result = _check_faiss()

    checks["vector_store"] = vector_store_result

    if vector_store_result.get("status") != "healthy":
        overall_healthy = False

    # --------------------------------------------------------
    # LLM
    # --------------------------------------------------------

    llm_result = _check_llm_configuration()

    checks["llm"] = llm_result

    # --------------------------------------------------------
    # FINAL RESPONSE
    # --------------------------------------------------------

    response: dict[str, Any] = {
        "status": (
            "ready"
            if overall_healthy
            else "not_ready"
        ),
        "service": SERVICE_NAME,
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "checks": checks,
    }

    if overall_healthy:
        return response

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content=response,
    )


# ============================================================
# DATABASE CHECK
# ============================================================

def _check_database() -> dict[str, Any]:
    """
    Check PostgreSQL connectivity.

    IMPORTANT:
    We intentionally do NOT call get_db() here.

    get_db() is a FastAPI generator dependency and calling
    it directly returns a generator instead of a Session.

    The SQLAlchemy engine is used directly for this health
    check.
    """

    start = time.perf_counter()

    try:
        from sqlalchemy import text

        # ----------------------------------------------------
        # Open database connection.
        # ----------------------------------------------------

        with engine.connect() as connection:

            # Simple PostgreSQL connectivity test.
            connection.execute(
                text("SELECT 1")
            )

        latency_ms = int(
            (
                time.perf_counter()
                - start
            )
            * 1000
        )

        return {
            "status": "healthy",
            "latency_ms": latency_ms,
        }

    except Exception as exc:

        latency_ms = int(
            (
                time.perf_counter()
                - start
            )
            * 1000
        )

        return {
            "status": "unhealthy",
            "latency_ms": latency_ms,
            "error": str(exc),
        }


# ============================================================
# FAISS CHECK
# ============================================================

def _check_faiss() -> dict[str, Any]:
    """
    Check whether the FAISS index exists and is non-empty.
    """

    from pathlib import Path

    index_path = os.getenv(
        "FAISS_INDEX_PATH",
        "data/indexes/documents.faiss",
    )

    path = Path(index_path)

    # --------------------------------------------------------
    # Check existence.
    # --------------------------------------------------------

    if not path.exists():

        return {
            "status": "unhealthy",
            "index_path": str(path),
            "error": (
                "FAISS index file does not exist."
            ),
        }

    # --------------------------------------------------------
    # Check that it is actually a file.
    # --------------------------------------------------------

    if not path.is_file():

        return {
            "status": "unhealthy",
            "index_path": str(path),
            "error": (
                "FAISS index path is not a file."
            ),
        }

    # --------------------------------------------------------
    # Check file size.
    # --------------------------------------------------------

    try:

        size_bytes = path.stat().st_size

    except OSError as exc:

        return {
            "status": "unhealthy",
            "index_path": str(path),
            "error": (
                f"Unable to read FAISS index: {exc}"
            ),
        }

    if size_bytes <= 0:

        return {
            "status": "unhealthy",
            "index_path": str(path),
            "size_bytes": size_bytes,
            "error": (
                "FAISS index file is empty."
            ),
        }

    # --------------------------------------------------------
    # Healthy.
    # --------------------------------------------------------

    return {
        "status": "healthy",
        "index_path": str(path),
        "size_bytes": size_bytes,
    }


# ============================================================
# LLM CONFIGURATION
# ============================================================

def _check_llm_configuration() -> dict[str, Any]:
    """
    Check LLM provider configuration.

    Supported providers:
    - Gemini
    - Groq

    This function does not make an external API request.
    """

    gemini_key = os.getenv(
        "GEMINI_API_KEY",
        "",
    ).strip()

    groq_key = os.getenv(
        "GROQ_API_KEY",
        "",
    ).strip()

    providers: list[str] = []

    # --------------------------------------------------------
    # Gemini.
    # --------------------------------------------------------

    if gemini_key:
        providers.append("gemini")

    # --------------------------------------------------------
    # Groq.
    # --------------------------------------------------------

    if groq_key:
        providers.append("groq")

    # --------------------------------------------------------
    # No providers.
    # --------------------------------------------------------

    if not providers:

        return {
            "status": "unconfigured",
            "providers": [],
            "message": (
                "No LLM API key configured."
            ),
        }

    # --------------------------------------------------------
    # At least one provider configured.
    # --------------------------------------------------------

    return {
        "status": "configured",
        "providers": providers,
    }