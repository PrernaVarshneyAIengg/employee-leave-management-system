"""Employee directory endpoint (administrators only)."""

from flask import Blueprint, jsonify
from sqlalchemy import select

from app.extensions import db
from app.models import ROLE_ADMIN, ROLE_EMPLOYEE, Employee
from app.utils.security import auth_required

employees_bp = Blueprint("employees", __name__, url_prefix="/api/employees")


@employees_bp.get("")
@auth_required(ROLE_ADMIN)
def list_employees():
    """List active employees (used by the admin filter dropdown)."""
    query = (
        select(Employee)
        .where(Employee.role == ROLE_EMPLOYEE, Employee.is_active.is_(True))
        .order_by(Employee.full_name)
    )
    employees = db.session.scalars(query).all()
    return jsonify({"employees": [e.to_dict() for e in employees]}), 200
