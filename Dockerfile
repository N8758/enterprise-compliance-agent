# ============================================================
# Enterprise Compliance Agent
# Production Docker Image
# ============================================================

FROM python:3.12-slim

# ------------------------------------------------------------
# Environment
# ------------------------------------------------------------

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

# ------------------------------------------------------------
# System dependencies
# ------------------------------------------------------------

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        curl \
        libpq-dev \
        gcc \
    && rm -rf /var/lib/apt/lists/*

# ------------------------------------------------------------
# Application directory
# ------------------------------------------------------------

WORKDIR /app

# ------------------------------------------------------------
# Install Python dependencies
# ------------------------------------------------------------

COPY requirements.txt /app/requirements.txt

RUN python -m pip install --upgrade pip \
    && pip install -r /app/requirements.txt

# ------------------------------------------------------------
# Copy application
# ------------------------------------------------------------

COPY app /app/app
COPY frontend /app/frontend
COPY scripts /app/scripts
COPY docs /app/docs

# Copy optional project files
COPY README.md /app/README.md

# ------------------------------------------------------------
# Create runtime directories
# ------------------------------------------------------------

RUN mkdir -p \
    /app/data \
    /app/data/documents \
    /app/data/indexes \
    /app/logs

# ------------------------------------------------------------
# Non-root user
# ------------------------------------------------------------

RUN useradd \
    --create-home \
    --shell /bin/bash \
    appuser \
    && chown -R appuser:appuser /app

USER appuser

# ------------------------------------------------------------
# Health check
# ------------------------------------------------------------

HEALTHCHECK \
    --interval=30s \
    --timeout=10s \
    --start-period=30s \
    --retries=3 \
    CMD curl \
        --fail \
        http://127.0.0.1:8000/health \
        || exit 1

# ------------------------------------------------------------
# Port
# ------------------------------------------------------------

EXPOSE 8000

# ------------------------------------------------------------
# Start FastAPI
# ------------------------------------------------------------

CMD [
    "uvicorn",
    "app.main:app",
    "--host",
    "0.0.0.0",
    "--port",
    "8000"
]