"""Server-side input validation. Client-side checks are never trusted."""

import re
from datetime import datetime

from app.models import LEAVE_STATUSES, STATUS_APPROVED, STATUS_REJECTED
from app.utils.errors import ValidationError

LEAVE_TYPES = ("Casual", "Sick", "Annual", "Unpaid")
# The only fields an employee may send when creating/updating a request.
EMPLOYEE_WRITABLE_FIELDS = ("leave_type", "start_date", "end_date", "reason")
DECISION_FIELDS = ("status", "admin_comment")
DECISION_STATUSES = (STATUS_APPROVED, STATUS_REJECTED)

MAX_TEXT_LENGTH = 500
MIN_PASSWORD_LENGTH = 8
DATE_FORMAT = "%Y-%m-%d"
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _parse_date(value, field, errors):
    """Parse a ``YYYY-MM-DD`` string; record an error and return None if bad."""
    if not isinstance(value, str):
        errors[field] = "Date must be a string in YYYY-MM-DD format."
        return None
    try:
        return datetime.strptime(value.strip(), DATE_FORMAT).date()
    except ValueError:
        errors[field] = "Date must be a valid date in YYYY-MM-DD format."
        return None


def _clean_text(value, field, errors, required=True):
    """Trim a text value and enforce presence and maximum length."""
    if value is None or (isinstance(value, str) and not value.strip()):
        if required:
            errors[field] = "This field is required."
        return None
    if not isinstance(value, str):
        errors[field] = "Value must be text."
        return None
    cleaned = value.strip()
    if len(cleaned) > MAX_TEXT_LENGTH:
        errors[field] = f"Must be at most {MAX_TEXT_LENGTH} characters."
        return None
    return cleaned


def _require_json_object(payload):
    """Ensure the request body is a JSON object."""
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object.")


def validate_leave_payload(payload, existing=None) -> dict:
    """Validate and normalise an employee create/update payload.

    Args:
        payload: Parsed JSON body.
        existing: The current ``LeaveRequest`` when updating (partial update
            allowed); ``None`` when creating (every field is required).

    Returns:
        A dict containing only the validated, normalised fields supplied.
    """
    _require_json_object(payload)
    errors = {}
    cleaned = {}

    # Reject protected fields such as status or admin_comment outright.
    unexpected = sorted(set(payload) - set(EMPLOYEE_WRITABLE_FIELDS))
    if unexpected:
        errors["fields"] = f"Field(s) not allowed: {', '.join(unexpected)}."

    for field in EMPLOYEE_WRITABLE_FIELDS:
        if field not in payload:
            if existing is None:
                errors[field] = "This field is required."
            continue

        value = payload[field]
        if field == "leave_type":
            allowed = {name.lower(): name for name in LEAVE_TYPES}
            match = allowed.get(str(value).strip().lower())
            if match is None:
                errors[field] = f"Must be one of: {', '.join(LEAVE_TYPES)}."
            else:
                cleaned[field] = match
        elif field in ("start_date", "end_date"):
            parsed = _parse_date(value, field, errors)
            if parsed is not None:
                cleaned[field] = parsed
        else:
            text = _clean_text(value, field, errors)
            if text is not None:
                cleaned[field] = text

    # Cross-field rule: start_date must be on or before end_date.
    start = cleaned.get("start_date", getattr(existing, "start_date", None))
    end = cleaned.get("end_date", getattr(existing, "end_date", None))
    if start and end and start > end and "end_date" not in errors:
        errors["end_date"] = "End date must not be before start date."

    if errors:
        raise ValidationError("Validation failed.", errors)
    return cleaned


def validate_decision_payload(payload) -> tuple:
    """Validate an admin decision; return ``(status, admin_comment)``."""
    _require_json_object(payload)
    errors = {}

    unexpected = sorted(set(payload) - set(DECISION_FIELDS))
    if unexpected:
        errors["fields"] = f"Field(s) not allowed: {', '.join(unexpected)}."

    status = payload.get("status")
    if status not in DECISION_STATUSES:
        errors["status"] = f"Must be one of: {', '.join(DECISION_STATUSES)}."

    comment = _clean_text(payload.get("admin_comment"), "admin_comment", errors, False)

    if errors:
        raise ValidationError("Validation failed.", errors)
    return status, comment


def validate_filters(args) -> dict:
    """Validate list filters taken from the query string."""
    errors = {}
    filters = {}

    status = args.get("status")
    if status:
        if status in LEAVE_STATUSES:
            filters["status"] = status
        else:
            errors["status"] = f"Must be one of: {', '.join(LEAVE_STATUSES)}."

    employee_id = args.get("employee_id")
    if employee_id:
        if employee_id.isdigit():
            filters["employee_id"] = int(employee_id)
        else:
            errors["employee_id"] = "Must be a number."

    for field in ("from_date", "to_date"):
        if args.get(field):
            parsed = _parse_date(args[field], field, errors)
            if parsed is not None:
                filters[field] = parsed

    if "from_date" in filters and "to_date" in filters:
        if filters["from_date"] > filters["to_date"]:
            errors["to_date"] = "To date must not be before from date."

    if errors:
        raise ValidationError("Invalid filters.", errors)
    return filters


def validate_email(email: str) -> str:
    """Normalise and validate an email address (used by login and the CLI)."""
    normalised = (email or "").strip().lower()
    if not EMAIL_PATTERN.match(normalised) or len(normalised) > 255:
        raise ValidationError("A valid email address is required.")
    return normalised


def validate_password(password: str) -> str:
    """Enforce a minimum password length when creating accounts."""
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
        )
    return password
