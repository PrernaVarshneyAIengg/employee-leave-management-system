"""Tests for client routes: sessions, protection, AJAX proxying and CSRF."""

from cachelib.file import FileSystemCache

from app import create_app
from app.config import TestingConfig
from tests.conftest import ADMIN_USER, EMPLOYEE_USER, FakeApiClient


def test_protected_page_redirects_to_login_when_signed_out(client):
    response = client.get("/dashboard")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_ajax_route_returns_401_json_when_signed_out(client):
    response = client.get("/ajax/leaves")

    assert response.status_code == 401
    assert response.get_json()["redirect"].endswith("/login")


def test_successful_login_stores_token_in_session_not_in_response(client, login_as):
    response = login_as(EMPLOYEE_USER)

    body = response.get_data(as_text=True)
    assert "fake-jwt-token" not in body  # Token is never sent to the browser.
    assert response.get_json()["redirect"].endswith("/dashboard")
    with client.session_transaction() as session:
        assert session["access_token"] == "fake-jwt-token"
        assert session["user"]["role"] == "Employee"


def test_failed_login_does_not_create_a_session(client, fake_api):
    fake_api.script(
        "POST", "/api/auth/login", {"error": "Invalid email or password."}, 401
    )

    response = client.post("/login", json={"email": "a@b.com", "password": "bad"})

    assert response.status_code == 401
    with client.session_transaction() as session:
        assert "access_token" not in session
    assert client.get("/dashboard").status_code == 302


def test_logout_clears_session_and_blocks_protected_pages(client, login_as):
    login_as(EMPLOYEE_USER)
    assert client.get("/dashboard").status_code == 200

    response = client.post("/logout")

    assert response.status_code == 200
    with client.session_transaction() as session:
        assert "access_token" not in session and "user" not in session
    after = client.get("/dashboard")
    assert after.status_code == 302 and after.headers["Location"].endswith("/login")


def test_employee_cannot_open_admin_page_or_decision_route(client, login_as, fake_api):
    login_as(EMPLOYEE_USER)

    page = client.get("/admin")
    decision = client.patch("/ajax/leaves/1/decision", json={"status": "Approved"})

    assert page.status_code == 302
    assert decision.status_code == 403
    assert not any(call["path"].endswith("/decision") for call in fake_api.calls)


def test_admin_is_sent_to_admin_dashboard(client, login_as):
    response = login_as(ADMIN_USER)

    assert response.get_json()["redirect"].endswith("/admin")
    assert client.get("/admin").status_code == 200


def test_ajax_proxy_attaches_session_token_and_returns_api_data(
    client, login_as, fake_api
):
    login_as(EMPLOYEE_USER)
    fake_api.script("GET", "/api/leaves", {"count": 0, "leaves": []}, 200)

    response = client.get("/ajax/leaves?status=Pending")

    assert response.status_code == 200
    call = fake_api.calls[-1]
    assert call["token"] == "fake-jwt-token"
    assert call["params"] == {"status": "Pending"}


def test_expired_api_token_clears_session_and_requests_login(
    client, login_as, fake_api
):
    login_as(EMPLOYEE_USER)
    fake_api.script("GET", "/api/leaves", {"error": "expired"}, 401)

    response = client.get("/ajax/leaves")

    assert response.status_code == 401
    assert response.get_json()["redirect"].endswith("/login")
    with client.session_transaction() as session:
        assert "access_token" not in session


def test_state_changing_request_without_csrf_token_is_rejected(tmp_path):
    class _CsrfConfig(TestingConfig):
        WTF_CSRF_ENABLED = True
        SESSION_CACHELIB = FileSystemCache(str(tmp_path / "sessions"))

    application = create_app(_CsrfConfig)
    application.extensions["api_client"] = FakeApiClient()
    test_client = application.test_client()

    response = test_client.post("/login", json={"email": "a@b.com", "password": "x"})

    assert response.status_code == 400
    assert "expired" in response.get_json()["error"]


def test_employee_registration_page_is_public(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert b"Create your account" in response.data


def test_registration_proxy_never_forwards_a_role(client, fake_api):
    fake_api.script("POST", "/api/auth/register", {"message": "created"}, 201)
    response = client.post("/register", json={
        "full_name": "New User", "email": "new@example.com",
        "password": "Strong-Pass-123", "role": "Admin"
    })
    assert response.status_code == 201
    assert fake_api.calls[-1]["json"] == {
        "full_name": "New User", "email": "new@example.com", "password": "Strong-Pass-123"
    }
