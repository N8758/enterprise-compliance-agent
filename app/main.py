"""
Enterprise Compliance-Aware Knowledge & Workflow Agent.

FastAPI application entrypoint.

Architecture:

Frontend
    ↓
FastAPI
    ↓
JWT + RBAC
    ↓
Services
    ↓
LangGraph
    ↓
FAISS + LLM + Governance
    ↓
PostgreSQL
"""

import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import (
    FastAPI,
    Request,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import (
    JSONResponse,
)

from app.config import get_settings

from app.api.routes_auth import (
    router as auth_router,
)

from app.api.routes_query import (
    router as query_router,
)

from app.api.routes_documents import (
    router as documents_router,
)

from app.api.routes_audit import (
    router as audit_router,
)

from app.api.routes_tickets import (
    router as tickets_router,
)

from app.api.routes_health import (
    router as health_router,
)


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "%(message)s"
    ),
)

logger = logging.getLogger(
    "enterprise-compliance-agent"
)


# ============================================================
# SETTINGS
# ============================================================

settings = get_settings()


# ============================================================
# APPLICATION LIFESPAN
# ============================================================

@asynccontextmanager
async def lifespan(
    app: FastAPI,
):
    """
    Application startup/shutdown lifecycle.

    Startup:
        - Create required directories
        - Log configuration
        - Prepare application resources

    Shutdown:
        - Release resources where necessary
    """

    logger.info(
        "Starting Enterprise Compliance Agent..."
    )

    # --------------------------------------------------------
    # Required directories
    # --------------------------------------------------------

    directories = [
        Path(
            "data"
        ),
        Path(
            "data/sample_docs"
        ),
        Path(
            "data/indexes"
        ),
        Path(
            "data/uploads"
        ),
        Path(
            "logs"
        ),
    ]

    for directory in directories:

        try:

            directory.mkdir(
                parents=True,
                exist_ok=True,
            )

        except Exception as exc:

            logger.warning(
                "Unable to create directory %s: %s",
                directory,
                exc,
            )

    # --------------------------------------------------------
    # Environment information
    # --------------------------------------------------------

    logger.info(
        "Environment: %s",
        getattr(
            settings,
            "environment",
            "development",
        ),
    )

    logger.info(
        "Application version: %s",
        getattr(
            settings,
            "app_version",
            "1.0.0",
        ),
    )

    # --------------------------------------------------------
    # LLM provider information
    # --------------------------------------------------------

    gemini_key = os.getenv(
        "GEMINI_API_KEY",
        "",
    ).strip()

    groq_key = os.getenv(
        "GROQ_API_KEY",
        "",
    ).strip()

    if gemini_key:

        logger.info(
            "Gemini provider configured."
        )

    if groq_key:

        logger.info(
            "Groq provider configured."
        )

    if not gemini_key and not groq_key:

        logger.warning(
            "No LLM provider API key configured."
        )

    # --------------------------------------------------------
    # Startup complete
    # --------------------------------------------------------

    logger.info(
        "Enterprise Compliance Agent started successfully."
    )

    yield

    # --------------------------------------------------------
    # Shutdown
    # --------------------------------------------------------

    logger.info(
        "Shutting down Enterprise Compliance Agent..."
    )

    logger.info(
        "Application shutdown complete."
    )


# ============================================================
# CREATE APPLICATION
# ============================================================

app = FastAPI(
    title=getattr(
        settings,
        "app_name",
        "Enterprise Compliance-Aware Knowledge & Workflow Agent",
    ),
    description=(
        "Enterprise RAG and agentic AI platform with "
        "LangGraph orchestration, FAISS retrieval, "
        "compliance verification, human escalation, "
        "PostgreSQL audit logging, and AI governance."
    ),
    version=getattr(
        settings,
        "app_version",
        "1.0.0",
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)


# ============================================================
# CORS
# ============================================================

cors_origins = os.getenv(
    "CORS_ORIGINS",
    "http://127.0.0.1:5500,"
    "http://localhost:5500,"
    "http://localhost:3000,"
    "http://localhost:5173,"
    "http://localhost:8501",
)

allowed_origins = [
    origin.strip()
    for origin in cors_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# REQUEST MIDDLEWARE
# ============================================================

@app.middleware(
    "http"
)
async def request_middleware(
    request: Request,
    call_next,
):
    """
    Add request ID and basic latency logging.

    This is separate from the governance audit logger.

    Governance audit records belong to the RAG workflow;
    this middleware tracks HTTP-level request information.
    """

    request_id = request.headers.get(
        "X-Request-ID"
    )

    if not request_id:

        request_id = str(
            uuid.uuid4()
        )

    request.state.request_id = (
        request_id
    )

    start_time = time.perf_counter()

    try:

        response = await call_next(
            request
        )

    except Exception:

        latency_ms = int(
            (
                time.perf_counter()
                - start_time
            )
            * 1000
        )

        logger.exception(
            "Unhandled request error | "
            "request_id=%s | "
            "method=%s | "
            "path=%s | "
            "latency_ms=%s",
            request_id,
            request.method,
            request.url.path,
            latency_ms,
        )

        raise

    latency_ms = int(
        (
            time.perf_counter()
            - start_time
        )
        * 1000
    )

    response.headers[
        "X-Request-ID"
    ] = request_id

    response.headers[
        "X-Response-Time-ms"
    ] = str(
        latency_ms
    )

    logger.info(
        "%s %s | status=%s | "
        "request_id=%s | latency_ms=%s",
        request.method,
        request.url.path,
        response.status_code,
        request_id,
        latency_ms,
    )

    return response


# ============================================================
# GLOBAL EXCEPTION HANDLER
# ============================================================

@app.exception_handler(
    Exception
)
async def global_exception_handler(
    request: Request,
    exc: Exception,
):
    """
    Final safety net for unhandled application errors.

    Internal exception details are logged but not exposed
    directly to the client.
    """

    request_id = getattr(
        request.state,
        "request_id",
        None,
    )

    logger.exception(
        "Unhandled application exception | "
        "request_id=%s | path=%s",
        request_id,
        request.url.path,
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "INTERNAL_SERVER_ERROR",
            "message": (
                "An unexpected error occurred."
            ),
            "request_id": request_id,
        },
    )


# ============================================================
# API ROUTERS
# ============================================================

# Authentication
app.include_router(
    auth_router
)

# Enterprise RAG query
app.include_router(
    query_router
)

# Document ingestion and management
app.include_router(
    documents_router
)

# AI governance and audit
app.include_router(
    audit_router
)

# Human-review tickets
app.include_router(
    tickets_router
)

# Health checks
app.include_router(
    health_router
)


# ============================================================
# ROOT ENDPOINT
# ============================================================

@app.get(
    "/",
    tags=[
        "System"
    ],
)
def root():
    """
    API root endpoint.
    """

    return {
        "success": True,
        "service": getattr(
            settings,
            "app_name",
            "enterprise-compliance-agent",
        ),
        "version": getattr(
            settings,
            "app_version",
            "1.0.0",
        ),
        "status": "running",
        "message": (
            "Enterprise Compliance-Aware "
            "Knowledge & Workflow Agent is running."
        ),
        "docs": "/docs",
        "health": "/health",
    }


# ============================================================
# API INFORMATION
# ============================================================

@app.get(
    "/api/info",
    tags=[
        "System"
    ],
)
def api_info():
    """
    Return basic API capabilities.
    """

    return {
        "success": True,
        "service": getattr(
            settings,
            "app_name",
            "enterprise-compliance-agent",
        ),
        "version": getattr(
            settings,
            "app_version",
            "1.0.0",
        ),
        "features": [
            "JWT Authentication",
            "Role-Based Access Control",
            "Enterprise Document Ingestion",
            "FAISS Vector Retrieval",
            "RAG",
            "LangGraph Agent Orchestration",
            "Gemini/Groq LLM",
            "Compliance Verification",
            "PII Detection",
            "High-Risk Clause Detection",
            "Human Escalation",
            "Compliance Tickets",
            "AI Governance",
            "Audit Logging",
            "Cost Tracking",
            "Latency Tracking",
        ],
    }


# ============================================================
# DEVELOPMENT RUNNER
# ============================================================

if __name__ == "__main__":

    import uvicorn

    host = os.getenv(
        "HOST",
        "0.0.0.0",
    )

    port = int(
        os.getenv(
            "PORT",
            "8000",
        )
    )

    reload_enabled = (
        os.getenv(
            "RELOAD",
            "true",
        ).lower()
        == "true"
    )

    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=reload_enabled,
    )