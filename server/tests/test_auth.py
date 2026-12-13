"""Authentication tests: login, token protection and password storage."""

from app.extensions import db
from app.models import Employee


def test_valid_login_returns_token_and_safe_user(client, alice_id):
    response = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "Test-Pass-123"},
    )

    body = response.get_json()
    assert response.status_code == 200
    assert body["access_token"]
    assert body["user"]["role"] == "Employee"
    assert "password_hash" not in body["user"]


def test_invalid_password_is_rejected_with_generic_message(client, alice_id):
    response = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Invalid email or password."
    assert "access_token" not in response.get_json()


def test_unknown_email_gets_same_message_as_wrong_password(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "whatever123"},
    )

    assert response.status_code == 401
    assert response.get_json()["error"] == "Invalid email or password."


def test_login_requires_email_and_password(client):
    response = client.post("/api/auth/login", json={"email": ""})

    assert response.status_code == 400


def test_me_requires_a_valid_token(client, alice_headers):
    assert client.get("/api/auth/me").status_code == 401
    bad = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert bad.status_code == 401

    good = client.get("/api/auth/me", headers=alice_headers)
    assert good.status_code == 200
    assert good.get_json()["user"]["email"] == "alice@example.com"


def test_password_is_stored_hashed(app, alice_id):
    employee = db.session.get(Employee, alice_id)

    assert employee.password_hash != "Test-Pass-123"
    assert employee.check_password("Test-Pass-123")


def test_employee_can_self_register(client):
    response = client.post("/api/auth/register", json={
        "full_name": "New Employee", "email": "NEW@EXAMPLE.COM", "password": "Strong-Pass-123"
    })
    assert response.status_code == 201
    assert response.get_json()["user"]["role"] == "Employee"
    assert response.get_json()["user"]["email"] == "new@example.com"


def test_public_registration_cannot_assign_admin_role(client):
    response = client.post("/api/auth/register", json={
        "full_name": "Attacker", "email": "attacker@example.com",
        "password": "Strong-Pass-123", "role": "Admin"
    })
    assert response.status_code == 400
