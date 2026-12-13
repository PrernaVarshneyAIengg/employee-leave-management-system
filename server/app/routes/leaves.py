"""Leave request endpoints (CRUD plus admin decision)."""

from flask import Blueprint, g, jsonify, request

from app.extensions import cache
from app.models import ROLE_ADMIN, ROLE_EMPLOYEE
from app.services import leave_service
from app.utils.security import auth_required
from app.utils.validators import (
    validate_decision_payload,
    validate_filters,
    validate_leave_payload,
)

leaves_bp = Blueprint("leaves", __name__, url_prefix="/api/leaves")


def _cache_key(current, filters) -> str:
    """Build a cache key scoped to the caller so private data never leaks."""
    filter_part = ",".join(f"{key}={filters[key]}" for key in sorted(filters))
    return f"leaves:{current.role}:{current.id}:{filter_part}"


@leaves_bp.get("")
@auth_required(ROLE_ADMIN, ROLE_EMPLOYEE)
def list_leaves():
    """List requests (admins: all, employees: only their own). Cached."""
    current = g.current_employee
    filters = validate_filters(request.args)
    key = _cache_key(current, filters)

    payload = cache.get(key)
    cache_state = "HIT"
    if payload is None:
        cache_state = "MISS"
        leaves = leave_service.list_leaves(current, filters)
        payload = {
            "count": len(leaves),
            "leaves": [leave.to_dict() for leave in leaves],
        }
        cache.set(key, payload)

    response = jsonify(payload)
    response.headers["X-Cache"] = cache_state  # Visible proof for the demo.
    return response, 200


@leaves_bp.post("")
@auth_required(ROLE_EMPLOYEE)
def create_leave():
    """Create a leave request for the current employee."""
    data = validate_leave_payload(request.get_json(silent=True))
    leave = leave_service.create_leave(g.current_employee, data)
    return jsonify({"leave": leave.to_dict()}), 201


@leaves_bp.get("/<int:leave_id>")
@auth_required(ROLE_ADMIN, ROLE_EMPLOYEE)
def get_leave(leave_id):
    """Return one request (admin or owner only)."""
    leave = leave_service.get_leave(g.current_employee, leave_id)
    return jsonify({"leave": leave.to_dict()}), 200


@leaves_bp.route("/<int:leave_id>", methods=["PUT", "PATCH"])
@auth_required(ROLE_EMPLOYEE)
def update_leave(leave_id):
    """Update permitted fields on the owner's Pending request."""
    current = g.current_employee
    existing = leave_service.get_leave(current, leave_id)
    data = validate_leave_payload(request.get_json(silent=True), existing=existing)
    leave = leave_service.update_leave(current, leave_id, data)
    return jsonify({"leave": leave.to_dict()}), 200


@leaves_bp.delete("/<int:leave_id>")
@auth_required(ROLE_EMPLOYEE)
def cancel_leave(leave_id):
    """Cancel (delete) the owner's Pending request."""
    leave_service.cancel_leave(g.current_employee, leave_id)
    return jsonify({"message": "Leave request cancelled."}), 200


@leaves_bp.patch("/<int:leave_id>/decision")
@auth_required(ROLE_ADMIN)
def decide_leave(leave_id):
    """Approve or reject a Pending request (administrators only)."""
    status, comment = validate_decision_payload(request.get_json(silent=True))
    leave = leave_service.decide_leave(g.current_employee, leave_id, status, comment)
    return jsonify({"leave": leave.to_dict()}), 200
