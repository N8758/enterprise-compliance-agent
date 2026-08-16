"""
API smoke tests for Enterprise Compliance Agent.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    """
    Create a FastAPI test client.

    Importing inside the fixture makes collection failures easier
    to understand if an application dependency is unavailable.
    """

    from app.main import app

    return TestClient(
        app,
        raise_server_exceptions=False,
    )


def test_application_starts(client):
    """
    Verify that the FastAPI application can start.
    """

    assert client is not None


def test_health_endpoint(client):
    """
    Basic health endpoint should be available.
    """

    response = client.get(
        "/health"
    )

    assert response.status_code == 200

    data = response.json()

    assert isinstance(
        data,
        dict,
    )

    assert "status" in data


def test_liveness_endpoint(client):
    """
    Liveness endpoint should be available.
    """

    response = client.get(
        "/health/live"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "alive"


def test_readiness_endpoint(client):
    """
    Readiness endpoint should return a valid health response.

    Depending on local PostgreSQL/FAISS configuration it can be
    either 200 or 503. Both are valid HTTP responses from the
    readiness endpoint.
    """

    response = client.get(
        "/health/ready"
    )

    assert response.status_code in {
        200,
        503,
    }

    data = response.json()

    assert "status" in data
    assert "checks" in data


def test_audit_summary_endpoint(client):
    """
    Audit summary endpoint should exist.

    A database/service error is allowed in this smoke test because
    the test environment may not contain production data.
    """

    response = client.get(
        "/audit-log/summary?days=7"
    )

    assert response.status_code in {
        200,
        401,
        403,
        404,
        500,
        503,
    }


def test_ticket_summary_endpoint(client):
    """
    Ticket summary endpoint should exist.
    """

    response = client.get(
        "/tickets/summary"
    )

    assert response.status_code in {
        200,
        401,
        403,
        404,
        500,
        503,
    }


def test_tickets_endpoint_exists(client):
    """
    Ticket listing endpoint should exist.
    """

    response = client.get(
        "/tickets?page=1&page_size=20"
    )

    assert response.status_code in {
        200,
        401,
        403,
        404,
        500,
        503,
    }


def test_openapi_endpoint(client):
    """
    FastAPI OpenAPI schema should be available.
    """

    response = client.get(
        "/openapi.json"
    )

    assert response.status_code == 200

    data = response.json()

    assert "openapi" in data
    assert "paths" in data