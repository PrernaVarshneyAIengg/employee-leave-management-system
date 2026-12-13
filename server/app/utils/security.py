"""Small security helpers (masking and decorators for authorization)."""

import logging
from functools import wraps

from flask import g, request
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request

from app.extensions import db
from app.models import Employee
from app.utils.errors import AuthenticationError, ForbiddenError

logger = logging.getLogger("leave_api.security")


def mask_email(email: str) -> str:
    """Return a log-safe version of an email, e.g. ``a***@example.com``."""
    if not email or "@" not in email:
        return "unknown"
    local_part, domain = email.split("@", 1)
    return f"{local_part[:1]}***@{domain}"


def auth_required(*allowed_roles):
    """Require a valid JWT and (optionally) one of ``allowed_roles``.

    The role is always re-read from the database, never trusted from the
    token alone, so a deactivated or demoted user loses access immediately.
    The authenticated employee is exposed as ``g.current_employee``.
    """

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            employee = db.session.get(Employee, int(get_jwt_identity()))

            if employee is None or not employee.is_active:
                logger.warning("Token rejected | reason=unknown_or_inactive_user")
                raise AuthenticationError()

            if allowed_roles and employee.role not in allowed_roles:
                logger.warning(
                    "Authorization denied | actor_id=%s role=%s required=%s %s %s",
                    employee.id,
                    employee.role,
                    "/".join(allowed_roles),
                    request.method,
                    request.path,
                )
                raise ForbiddenError()

            g.current_employee = employee
            return view(*args, **kwargs)

        return wrapper

    return decorator
