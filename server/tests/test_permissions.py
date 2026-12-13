"""Role-based access control and ownership tests (server-side security)."""

from app.extensions import db
from app.models import LeaveRequest


def test_employee_sees_only_own_requests(
    client, alice_headers, alice_id, bob_id, make_leave
):
    own_id = make_leave(alice_id)
    make_leave(bob_id)

    response = client.get("/api/leaves", headers=alice_headers)

    ids = [leave["id"] for leave in response.get_json()["leaves"]]
    assert ids == [own_id]


def test_employee_cannot_widen_scope_with_employee_id_filter(
    client, alice_headers, alice_id, bob_id, make_leave
):
    make_leave(alice_id)
    make_leave(bob_id)

    response = client.get(f"/api/leaves?employee_id={bob_id}", headers=alice_headers)

    owners = {leave["employee_id"] for leave in response.get_json()["leaves"]}
    assert owners == {alice_id}


def test_employee_cannot_read_another_employees_request(
    client, alice_headers, bob_id, make_leave
):
    bobs_leave = make_leave(bob_id)

    response = client.get(f"/api/leaves/{bobs_leave}", headers=alice_headers)

    assert response.status_code == 404


def test_employee_cannot_edit_or_cancel_another_employees_request(
    client, alice_headers, bob_id, make_leave
):
    bobs_leave = make_leave(bob_id)

    edit = client.patch(
        f"/api/leaves/{bobs_leave}", headers=alice_headers, json={"reason": "Hacked"}
    )
    cancel = client.delete(f"/api/leaves/{bobs_leave}", headers=alice_headers)

    assert edit.status_code == 404
    assert cancel.status_code == 404
    stored = db.session.get(LeaveRequest, bobs_leave)
    assert stored is not None and stored.reason == "Family function"


def test_employee_cannot_approve_or_reject(client, alice_headers, alice_id, make_leave):
    leave_id = make_leave(alice_id)

    response = client.patch(
        f"/api/leaves/{leave_id}/decision",
        headers=alice_headers,
        json={"status": "Approved"},
    )

    assert response.status_code == 403
    assert db.session.get(LeaveRequest, leave_id).status == "Pending"


def test_employee_cannot_set_status_through_create_or_update(
    client, alice_headers, alice_id, make_leave, valid_payload
):
    leave_id = make_leave(alice_id)

    create = client.post(
        "/api/leaves",
        headers=alice_headers,
        json={**valid_payload, "status": "Approved"},
    )
    update = client.patch(
        f"/api/leaves/{leave_id}",
        headers=alice_headers,
        json={"status": "Approved", "admin_comment": "self approved"},
    )

    assert create.status_code == 400
    assert update.status_code == 400
    stored = db.session.get(LeaveRequest, leave_id)
    assert stored.status == "Pending" and stored.admin_comment is None


def test_admin_can_view_all_requests_and_filter_by_status(
    client, admin_headers, alice_id, bob_id, make_leave
):
    make_leave(alice_id)
    make_leave(bob_id, status="Approved")

    everything = client.get("/api/leaves", headers=admin_headers)
    approved = client.get("/api/leaves?status=Approved", headers=admin_headers)

    assert everything.get_json()["count"] == 2
    assert approved.get_json()["count"] == 1


def test_admin_can_approve_pending_request_with_comment(
    client, admin_headers, alice_id, make_leave
):
    leave_id = make_leave(alice_id)

    response = client.patch(
        f"/api/leaves/{leave_id}/decision",
        headers=admin_headers,
        json={"status": "Approved", "admin_comment": "Enjoy!"},
    )

    stored = db.session.get(LeaveRequest, leave_id)
    assert response.status_code == 200
    assert stored.status == "Approved" and stored.admin_comment == "Enjoy!"


def test_admin_cannot_change_an_already_decided_request(
    client, admin_headers, alice_id, make_leave
):
    leave_id = make_leave(alice_id, status="Approved")

    response = client.patch(
        f"/api/leaves/{leave_id}/decision",
        headers=admin_headers,
        json={"status": "Rejected"},
    )

    assert response.status_code == 409
    assert db.session.get(LeaveRequest, leave_id).status == "Approved"


def test_admin_decision_rejects_invalid_status(
    client, admin_headers, alice_id, make_leave
):
    leave_id = make_leave(alice_id)

    response = client.patch(
        f"/api/leaves/{leave_id}/decision",
        headers=admin_headers,
        json={"status": "Maybe"},
    )

    assert response.status_code == 400
    assert db.session.get(LeaveRequest, leave_id).status == "Pending"


def test_admin_cannot_create_leave_and_employee_cannot_list_employees(
    client, admin_headers, alice_headers, valid_payload
):
    assert (
        client.post(
            "/api/leaves", headers=admin_headers, json=valid_payload
        ).status_code
        == 403
    )
    assert client.get("/api/employees", headers=alice_headers).status_code == 403
    assert client.get("/api/employees", headers=admin_headers).status_code == 200
