"""Authentication endpoints: login and current-user lookup."""

import logging

from flask import Blueprint, g, jsonify, request
from flask_jwt_extended import create_access_token
from sqlalchemy import select
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import Employee
from app.utils.errors import AuthenticationError, ConflictError, ValidationError
from app.utils.security import auth_required, mask_email
from app.utils.validators import validate_email, validate_password

logger = logging.getLogger("leave_api.auth")
auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

# Used to keep response time similar when the email does not exist.
_DUMMY_HASH = generate_password_hash("not-a-real-password")


@auth_bp.post("/login")
def login():
    """Validate credentials and issue a short-lived access token."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")

    email = str(payload.get("email") or "").strip().lower()
    password = payload.get("password")
    if not email or not isinstance(password, str) or not password:
        raise ValidationError("Email and password are required.")

    employee = db.session.scalar(select(Employee).where(Employee.email == email))

    if employee is None:
        check_password_hash(_DUMMY_HASH, password)  # Equalise timing.
        valid = False
    else:
        valid = employee.is_active and employee.check_password(password)

    if not valid:
        logger.warning("Login failed | email=%s", mask_email(email))
        # Same message for unknown email and wrong password.
        raise AuthenticationError("Invalid email or password.")

    token = create_access_token(
        identity=str(employee.id), additional_claims={"role": employee.role}
    )
    logger.info("Login success | employee_id=%s role=%s", employee.id, employee.role)

    # Never cache authentication responses.
    response = jsonify({"access_token": token, "user": employee.to_dict()})
    response.headers["Cache-Control"] = "no-store"
    return response, 200


@auth_bp.post("/register")
def register_employee():
    """Public self-registration is restricted to the Employee role."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")

    # Never accept a role from the browser: public registration creates Employees only.
    allowed = {"full_name", "email", "password"}
    unexpected = sorted(set(payload) - allowed)
    if unexpected:
        raise ValidationError(
            "Registration contains unsupported fields.",
            {"fields": ", ".join(unexpected)},
        )

    raw_name = payload.get("full_name")
    if not isinstance(raw_name, str):
        raise ValidationError("Please provide a valid full name.")
    name = raw_name.strip()
    if not name or len(name) > 120:
        raise ValidationError("Please provide a name (maximum 120 characters).")
    email = validate_email(payload.get("email"))
    validate_password(payload.get("password"))
    if db.session.scalar(select(Employee).where(Employee.email == email)):
        raise ConflictError("An account with this email already exists.")

    employee = Employee(full_name=name, email=email, role="Employee")
    employee.set_password(payload["password"])
    db.session.add(employee)
    db.session.commit()
    logger.info("Employee self-registration | employee_id=%s", employee.id)
    return jsonify(
        {
            "message": "Employee account created. You can now sign in.",
            "user": employee.to_dict(),
        }
    ), 201


@auth_bp.get("/me")
@auth_required()
def me():
    """Return the authenticated user's profile."""
    response = jsonify({"user": g.current_employee.to_dict()})
    response.headers["Cache-Control"] = "no-store"
    return response, 200
