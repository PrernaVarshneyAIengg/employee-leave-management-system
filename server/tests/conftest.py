"""Shared pytest fixtures for the API test suite.

Every test gets a brand-new in-memory SQLite database, so tests are
independent, repeatable and never touch development or production data.
"""

from datetime import date

import pytest

from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.models import ROLE_ADMIN, ROLE_EMPLOYEE, Employee, LeaveRequest

# Throw-away password used only inside the test suite.
TEST_PASSWORD = "Test-Pass-123"


@pytest.fixture()
def app():
    """Create an app wired to an isolated in-memory database."""
    application = create_app(TestingConfig)
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Flask test client (no development server needed)."""
    return app.test_client()


def _create_user(full_name, email, role):
    """Insert a user directly into the test database."""
    user = Employee(full_name=full_name, email=email, role=role)
    user.set_password(TEST_PASSWORD)
    db.session.add(user)
    db.session.commit()
    return user.id


@pytest.fixture()
def admin_id(app):
    return _create_user("Ada Admin", "admin@example.com", ROLE_ADMIN)


@pytest.fixture()
def alice_id(app):
    return _create_user("Alice Employee", "alice@example.com", ROLE_EMPLOYEE)


@pytest.fixture()
def bob_id(app):
    return _create_user("Bob Employee", "bob@example.com", ROLE_EMPLOYEE)


def _headers_for(client, email):
    """Log in through the real endpoint and build an Authorization header."""
    response = client.post(
        "/api/auth/login", json={"email": email, "password": TEST_PASSWORD}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.get_json()['access_token']}"}


@pytest.fixture()
def admin_headers(client, admin_id):
    return _headers_for(client, "admin@example.com")


@pytest.fixture()
def alice_headers(client, alice_id):
    return _headers_for(client, "alice@example.com")


@pytest.fixture()
def bob_headers(client, bob_id):
    return _headers_for(client, "bob@example.com")


@pytest.fixture()
def make_leave(app):
    """Factory that inserts a leave request directly and returns its id."""

    def _make(employee_id, status="Pending"):
        leave = LeaveRequest(
            employee_id=employee_id,
            leave_type="Casual",
            start_date=date(2026, 12, 18),
            end_date=date(2026, 12, 20),
            reason="Family function",
            status=status,
        )
        db.session.add(leave)
        db.session.commit()
        return leave.id

    return _make


@pytest.fixture()
def valid_payload():
    """A valid create-leave payload."""
    return {
        "leave_type": "Casual",
        "start_date": "2026-12-18",
        "end_date": "2026-12-20",
        "reason": "Personal work",
    }
