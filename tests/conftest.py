"""
Pytest configuration and shared test fixtures.

Creates an isolated SQLite database for tests and ensures that
all SQLAlchemy tables, including the users table, exist before
authentication tests run.
"""

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# ------------------------------------------------------------------
# Force test environment before importing application components.
# ------------------------------------------------------------------

os.environ.setdefault("APP_ENV", "testing")
os.environ.setdefault("ENVIRONMENT", "testing")

# ------------------------------------------------------------------
# Application imports
# ------------------------------------------------------------------

from app.db.models import Base
from app.db.session import get_db
from app.main import app


# ------------------------------------------------------------------
# SQLite test database
# ------------------------------------------------------------------

TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={
        "check_same_thread": False,
    },
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


# ------------------------------------------------------------------
# Create all database tables
# ------------------------------------------------------------------

@pytest.fixture(scope="session", autouse=True)
def create_test_database():
    """
    Create all SQLAlchemy tables once for the complete test session.
    """

    Base.metadata.create_all(
        bind=test_engine
    )

    yield

    Base.metadata.drop_all(
        bind=test_engine
    )


# ------------------------------------------------------------------
# Database session fixture
# ------------------------------------------------------------------

@pytest.fixture()
def db_session():
    """
    Provide a clean SQLAlchemy session for a test.
    """

    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()


# ------------------------------------------------------------------
# FastAPI database override
# ------------------------------------------------------------------

@pytest.fixture()
def client(db_session):
    """
    FastAPI TestClient using the isolated SQLite test database.
    """

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[
        get_db
    ] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# ------------------------------------------------------------------
# Cleanup database between tests
# ------------------------------------------------------------------

@pytest.fixture(autouse=True)
def clean_database(db_session):
    """
    Keep tests isolated by clearing table data after each test.
    """

    yield

    db_session.rollback()

    # Delete rows from all tables in reverse dependency order.
    for table in reversed(Base.metadata.sorted_tables):
        db_session.execute(
            table.delete()
        )

    db_session.commit()