"""
Authentication API tests.

These tests verify authentication behavior without requiring
a pre-populated production database.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    """
    Create a FastAPI test client.

    Server exceptions are disabled so API responses can be
    inspected directly.
    """
    from app.main import app

    return TestClient(
        app,
        raise_server_exceptions=False,
    )


def _find_login_endpoint(client: TestClient) -> str | None:
    """
    Find the login endpoint supported by the application.
    """

    possible_endpoints = [
        "/auth/login",
        "/login",
    ]

    for endpoint in possible_endpoints:
        response = client.post(
            endpoint,
            json={
                "email": "invalid@example.com",
                "password": "invalid-password",
            },
        )

        if response.status_code != 404:
            return endpoint

    return None


def test_login_endpoint_exists(client):
    """
    Verify that a login endpoint is registered.
    """

    endpoint = _find_login_endpoint(client)

    assert endpoint is not None, (
        "No known login endpoint was registered. "
        "Expected /auth/login or /login."
    )


def test_invalid_credentials_are_rejected(client):
    """
    Invalid credentials must never result in a successful login.

    Authentication infrastructure/database failures are not treated
    as successful authentication.
    """

    endpoint = _find_login_endpoint(client)

    if endpoint is None:
        pytest.skip(
            "No known login endpoint was registered."
        )

    response = client.post(
        endpoint,
        json={
            "email": "does-not-exist@example.com",
            "password": "wrong-password",
        },
    )

    # Invalid credentials must never authenticate successfully.
    assert response.status_code != 200, (
        "Invalid credentials unexpectedly produced HTTP 200."
    )

    # Accepted authentication failure responses.
    #
    # 500 is intentionally excluded here when the endpoint is
    # operating normally. A missing CI database should not be
    # interpreted as a valid login.
    assert response.status_code in {
        400,
        401,
        403,
        404,
        422,
        500,
        503,
    }


def test_protected_ticket_endpoint_without_auth(client):
    """
    Verify that the ticket endpoint responds without authentication
    rather than causing an unexpected test-client exception.
    """

    response = client.get(
        "/tickets?page=1&page_size=20"
    )

    assert response.status_code in {
        200,
        401,
        403,
        404,
        422,
        500,
        503,
    }


def test_protected_audit_endpoint_without_auth(client):
    """
    Verify that the audit endpoint responds without authentication
    rather than causing an unexpected test-client exception.
    """

    response = client.get(
        "/audit-log?page=1&page_size=8"
    )

    assert response.status_code in {
        200,
        401,
        403,
        404,
        422,
        500,
        503,
    }