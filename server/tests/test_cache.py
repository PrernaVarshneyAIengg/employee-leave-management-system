"""Caching tests: hits, per-user key scoping and invalidation."""


def _list(client, headers, query=""):
    return client.get(f"/api/leaves{query}", headers=headers)


def test_second_read_is_served_from_cache(client, alice_headers):
    first = _list(client, alice_headers)
    second = _list(client, alice_headers)

    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"


def test_create_invalidates_cached_list(client, alice_headers, valid_payload):
    assert _list(client, alice_headers).get_json()["count"] == 0
    assert _list(client, alice_headers).headers["X-Cache"] == "HIT"

    client.post("/api/leaves", headers=alice_headers, json=valid_payload)

    fresh = _list(client, alice_headers)
    assert fresh.headers["X-Cache"] == "MISS"
    assert fresh.get_json()["count"] == 1


def test_admin_decision_invalidates_cached_lists(
    client, admin_headers, alice_headers, alice_id, make_leave
):
    leave_id = make_leave(alice_id)
    assert _list(client, admin_headers).get_json()["leaves"][0]["status"] == "Pending"
    assert _list(client, admin_headers).headers["X-Cache"] == "HIT"

    client.patch(
        f"/api/leaves/{leave_id}/decision",
        headers=admin_headers,
        json={"status": "Rejected", "admin_comment": "Busy period"},
    )

    fresh = _list(client, admin_headers).get_json()["leaves"][0]
    assert fresh["status"] == "Rejected"
    # The employee must also see the new decision, not stale cached data.
    assert _list(client, alice_headers).get_json()["leaves"][0]["status"] == "Rejected"


def test_cache_keys_are_isolated_per_user(
    client, alice_headers, bob_headers, alice_id, make_leave
):
    make_leave(alice_id)
    assert _list(client, alice_headers).get_json()["count"] == 1

    bobs_view = _list(client, bob_headers)

    assert bobs_view.get_json()["count"] == 0
    assert bobs_view.headers["X-Cache"] == "MISS"
