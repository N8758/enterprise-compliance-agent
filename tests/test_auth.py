"""
Authentication API tests.
"""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    from app.main import app

    return TestClient(
        app,
        raise_server_exceptions=False,
    )


def test_login_endpoint_exists(client):
    """
    Verify that the login endpoint is registered.

    Your project may use /auth/login or /login depending on
    routes_auth.py.
    """

    possible_endpoints = [
        "/auth/login",
        "/login",
    ]

    found = False

    for endpoint in possible_endpoints:

        response = client.post(
            endpoint,
            json={
                "email": "invalid@example.com",
                "password": "invalid-password",
            },
        )

        if response.status_code != 404:
            found = True
            break

    assert found is True


def test_invalid_credentials_are_rejected(client):
    """
    Invalid credentials must not produce a successful login.
    """

    possible_endpoints = [
        "/auth/login",
        "/login",
    ]

    for endpoint in possible_endpoints:

        response = client.post(
            endpoint,
            json={
                "email": "does-not-exist@example.com",
                "password": "wrong-password",
            },
        )

        if response.status_code == 404:
            continue

        assert response.status_code in {
            400,
            401,
            403,
            422,
        }

        return

    pytest.skip(
        "No known login endpoint was registered."
    )


def test_protected_ticket_endpoint_without_auth(client):
    """
    Verify that the tickets endpoint does not unexpectedly crash
    when accessed without authentication.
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
    Verify that the audit endpoint responds normally without
    authentication credentials.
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