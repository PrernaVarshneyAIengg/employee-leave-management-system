"""CRUD and validation tests for the leave request endpoints."""

from app.extensions import db
from app.models import LeaveRequest


def test_create_leave_persists_pending_request(client, alice_headers, valid_payload):
    response = client.post("/api/leaves", headers=alice_headers, json=valid_payload)

    body = response.get_json()["leave"]
    assert response.status_code == 201
    assert body["status"] == "Pending"
    assert body["days"] == 3
    assert db.session.get(LeaveRequest, body["id"]) is not None


def test_list_returns_created_request(client, alice_headers, valid_payload):
    client.post("/api/leaves", headers=alice_headers, json=valid_payload)

    response = client.get("/api/leaves", headers=alice_headers)

    assert response.status_code == 200
    assert response.get_json()["count"] == 1


def test_missing_fields_are_rejected(client, alice_headers):
    response = client.post(
        "/api/leaves", headers=alice_headers, json={"leave_type": "Casual"}
    )

    details = response.get_json()["details"]
    assert response.status_code == 400
    assert {"start_date", "end_date", "reason"} <= set(details)


def test_end_date_before_start_date_is_rejected(client, alice_headers, valid_payload):
    valid_payload.update(start_date="2026-12-20", end_date="2026-12-18")

    response = client.post("/api/leaves", headers=alice_headers, json=valid_payload)

    assert response.status_code == 400
    assert "end_date" in response.get_json()["details"]


def test_invalid_date_format_and_leave_type_are_rejected(
    client, alice_headers, valid_payload
):
    valid_payload.update(start_date="18/12/2026", leave_type="Holiday")

    response = client.post("/api/leaves", headers=alice_headers, json=valid_payload)

    details = response.get_json()["details"]
    assert response.status_code == 400
    assert "start_date" in details and "leave_type" in details


def test_owner_can_update_pending_request(client, alice_headers, alice_id, make_leave):
    leave_id = make_leave(alice_id)

    response = client.patch(
        f"/api/leaves/{leave_id}", headers=alice_headers, json={"reason": "Updated"}
    )

    assert response.status_code == 200
    assert db.session.get(LeaveRequest, leave_id).reason == "Updated"


def test_owner_can_cancel_pending_request(client, alice_headers, alice_id, make_leave):
    leave_id = make_leave(alice_id)

    response = client.delete(f"/api/leaves/{leave_id}", headers=alice_headers)

    assert response.status_code == 200
    assert db.session.get(LeaveRequest, leave_id) is None


def test_decided_request_cannot_be_edited_or_cancelled(
    client, alice_headers, alice_id, make_leave
):
    leave_id = make_leave(alice_id, status="Approved")

    edit = client.patch(
        f"/api/leaves/{leave_id}", headers=alice_headers, json={"reason": "Changed"}
    )
    cancel = client.delete(f"/api/leaves/{leave_id}", headers=alice_headers)

    assert edit.status_code == 409
    assert cancel.status_code == 409
    assert db.session.get(LeaveRequest, leave_id).reason == "Family function"


def test_unauthenticated_request_gets_401(client):
    assert client.get("/api/leaves").status_code == 401
    assert client.post("/api/leaves", json={}).status_code == 401
