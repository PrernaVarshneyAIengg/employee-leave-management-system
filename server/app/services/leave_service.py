"""Business logic for leave requests.

Routes stay thin; every rule (ownership, status transitions, cache
invalidation, audit logging) lives here so it is easy to test.
"""

import logging

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.extensions import cache, db
from app.models import ROLE_ADMIN, STATUS_PENDING, LeaveRequest
from app.utils.errors import ConflictError, NotFoundError

logger = logging.getLogger("leave_api.leaves")


def list_leaves(current, filters) -> list:
    """Return leave requests visible to ``current`` after applying filters."""
    query = select(LeaveRequest).options(joinedload(LeaveRequest.employee))

    if current.role == ROLE_ADMIN:
        if "employee_id" in filters:
            query = query.where(LeaveRequest.employee_id == filters["employee_id"])
    else:
        # Employees are always scoped to their own records, whatever they send.
        query = query.where(LeaveRequest.employee_id == current.id)

    if "status" in filters:
        query = query.where(LeaveRequest.status == filters["status"])
    if "from_date" in filters:  # request overlaps the range's start
        query = query.where(LeaveRequest.end_date >= filters["from_date"])
    if "to_date" in filters:  # request overlaps the range's end
        query = query.where(LeaveRequest.start_date <= filters["to_date"])

    query = query.order_by(LeaveRequest.created_at.desc(), LeaveRequest.id.desc())
    return db.session.scalars(query).all()


def get_leave(current, leave_id) -> LeaveRequest:
    """Return one request if the caller is an admin or its owner."""
    leave = db.session.get(LeaveRequest, leave_id)
    if leave is None:
        raise NotFoundError("Leave request not found.")

    if current.role != ROLE_ADMIN and leave.employee_id != current.id:
        # Report 404 (not 403) so request IDs of other users are not revealed.
        logger.warning(
            "Ownership violation | actor_id=%s leave_id=%s action=read",
            current.id,
            leave_id,
        )
        raise NotFoundError("Leave request not found.")
    return leave


def _get_owned_pending(current, leave_id, action) -> LeaveRequest:
    """Return the caller's own request, enforcing the Pending-only rule."""
    leave = db.session.get(LeaveRequest, leave_id)
    if leave is None or leave.employee_id != current.id:
        if leave is not None:
            logger.warning(
                "Ownership violation | actor_id=%s leave_id=%s action=%s",
                current.id,
                leave_id,
                action,
            )
        raise NotFoundError("Leave request not found.")

    if leave.status != STATUS_PENDING:
        raise ConflictError(f"Only Pending requests can be changed ({leave.status}).")
    return leave


def create_leave(current, data) -> LeaveRequest:
    """Create a Pending request owned by ``current``."""
    leave = LeaveRequest(employee_id=current.id, **data)
    db.session.add(leave)
    db.session.commit()
    cache.clear()  # Cached lists are now stale.
    logger.info("Leave created | leave_id=%s actor_id=%s", leave.id, current.id)
    return leave


def update_leave(current, leave_id, data) -> LeaveRequest:
    """Update permitted fields on the caller's own Pending request."""
    leave = _get_owned_pending(current, leave_id, "update")
    for field, value in data.items():
        setattr(leave, field, value)
    db.session.commit()
    cache.clear()
    logger.info("Leave updated | leave_id=%s actor_id=%s", leave.id, current.id)
    return leave


def cancel_leave(current, leave_id) -> None:
    """Delete (cancel) the caller's own Pending request."""
    leave = _get_owned_pending(current, leave_id, "cancel")
    db.session.delete(leave)
    db.session.commit()
    cache.clear()
    logger.info("Leave cancelled | leave_id=%s actor_id=%s", leave_id, current.id)


def decide_leave(admin, leave_id, status, comment) -> LeaveRequest:
    """Approve or reject a Pending request (administrators only)."""
    leave = db.session.get(LeaveRequest, leave_id)
    if leave is None:
        raise NotFoundError("Leave request not found.")

    if leave.status != STATUS_PENDING:
        raise ConflictError(f"This request has already been {leave.status}.")

    leave.status = status
    leave.admin_comment = comment
    db.session.commit()
    cache.clear()
    logger.info(
        "Leave decided | leave_id=%s actor_id=%s decision=%s",
        leave.id,
        admin.id,
        status,
    )
    return leave
