"""SQLAlchemy models.

Relationship: one ``Employee`` has many ``LeaveRequest`` records, and each
``LeaveRequest`` belongs to exactly one ``Employee``.
"""

from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db

ROLE_ADMIN = "Admin"
ROLE_EMPLOYEE = "Employee"
ROLES = (ROLE_ADMIN, ROLE_EMPLOYEE)

STATUS_PENDING = "Pending"
STATUS_APPROVED = "Approved"
STATUS_REJECTED = "Rejected"
LEAVE_STATUSES = (STATUS_PENDING, STATUS_APPROVED, STATUS_REJECTED)


def utc_now() -> datetime:
    """Return the current time as a timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def _sql_in_list(values) -> str:
    """Build a quoted SQL list such as ``'Admin', 'Employee'``."""
    return ", ".join(f"'{value}'" for value in values)


class Employee(db.Model):
    """A person who can sign in (an Employee or an Admin)."""

    __tablename__ = "employees"
    __table_args__ = (
        db.CheckConstraint(f"role IN ({_sql_in_list(ROLES)})", name="ck_employee_role"),
    )

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_EMPLOYEE)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    # One employee -> many leave requests (the "one" side).
    leave_requests = db.relationship(
        "LeaveRequest",
        back_populates="employee",
        cascade="all, delete-orphan",
    )

    def set_password(self, raw_password: str) -> None:
        """Hash and store a password (the plain text is never saved)."""
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Return True when ``raw_password`` matches the stored hash."""
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self) -> dict:
        """Serialize safe fields only (never the password hash)."""
        return {
            "id": self.id,
            "full_name": self.full_name,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
        }


class LeaveRequest(db.Model):
    """A leave request submitted by exactly one employee."""

    __tablename__ = "leave_requests"
    __table_args__ = (
        db.CheckConstraint(
            f"status IN ({_sql_in_list(LEAVE_STATUSES)})", name="ck_leave_status"
        ),
        db.CheckConstraint("end_date >= start_date", name="ck_leave_date_range"),
    )

    id = db.Column(db.Integer, primary_key=True)
    # Many leave requests -> one employee (the "many" side).
    employee_id = db.Column(
        db.Integer, db.ForeignKey("employees.id"), nullable=False, index=True
    )
    leave_type = db.Column(db.String(30), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), nullable=False, default=STATUS_PENDING)
    admin_comment = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    employee = db.relationship("Employee", back_populates="leave_requests")

    def to_dict(self) -> dict:
        """Serialize the request, including the owner's name for the UI."""
        return {
            "id": self.id,
            "employee_id": self.employee_id,
            "employee_name": self.employee.full_name if self.employee else None,
            "leave_type": self.leave_type,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "days": (self.end_date - self.start_date).days + 1,
            "reason": self.reason,
            "status": self.status,
            "admin_comment": self.admin_comment,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
