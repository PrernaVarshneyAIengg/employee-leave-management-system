"""Shared fixtures for the client test suite.

The REST API is replaced by a small fake so the client routes, sessions
and CSRF handling can be tested without starting any server.
"""

import pytest
from cachelib.file import FileSystemCache

from app import create_app
from app.config import TestingConfig

EMPLOYEE_USER = {
    "id": 2,
    "full_name": "Alice Employee",
    "role": "Employee",
    "email": "alice@example.com",
    "is_active": True,
}
ADMIN_USER = {
    "id": 1,
    "full_name": "Ada Admin",
    "role": "Admin",
    "email": "admin@example.com",
    "is_active": True,
}


class FakeApiClient:
    """Records calls and returns scripted ``(data, status)`` responses."""

    def __init__(self):
        self.responses = {}
        self.calls = []

    def script(self, method, path, data, status=200):
        """Define the response for a given method and path."""
        self.responses[(method, path)] = (data, status)

    def request(self, method, path, token=None, json=None, params=None):
        self.calls.append(
            {
                "method": method,
                "path": path,
                "token": token,
                "json": json,
                "params": params,
            }
        )
        return self.responses.get((method, path), ({"error": "not scripted"}, 500))


@pytest.fixture()
def app(tmp_path):
    """Client app using a temporary session folder and a fake API."""

    class _Config(TestingConfig):
        SESSION_CACHELIB = FileSystemCache(str(tmp_path / "sessions"))

    application = create_app(_Config)
    application.extensions["api_client"] = FakeApiClient()
    return application


@pytest.fixture()
def fake_api(app):
    return app.extensions["api_client"]


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def login_as(client, fake_api):
    """Return a function that signs the test client in as a given user."""

    def _login(user):
        fake_api.script(
            "POST",
            "/api/auth/login",
            {"access_token": "fake-jwt-token", "user": user},
            200,
        )
        response = client.post(
            "/login", json={"email": user["email"], "password": "irrelevant"}
        )
        assert response.status_code == 200
        return response

    return _login
