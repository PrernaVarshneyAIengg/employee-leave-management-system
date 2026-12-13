"""Client routes: HTML pages plus JSON endpoints used by jQuery AJAX.

The browser only talks to these routes. Each AJAX route calls the REST API
server-side and attaches the access token stored in the server-side session,
so the token is never exposed to JavaScript.
"""

import logging
from functools import wraps

from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

logger = logging.getLogger("leave_client.routes")
main_bp = Blueprint("main", __name__)

ROLE_ADMIN = "Admin"
ROLE_EMPLOYEE = "Employee"


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def _api():
    """Return the ApiClient configured for this app."""
    return current_app.extensions["api_client"]


def _home_for(role: str) -> str:
    """Return the landing page URL for a role."""
    endpoint = "main.admin_page" if role == ROLE_ADMIN else "main.employee_page"
    return url_for(endpoint)


def login_required(*roles, api=False):
    """Protect a route; ``api=True`` answers with JSON instead of redirecting."""

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = session.get("user")

            if not user or not session.get("access_token"):
                if api:
                    return (
                        jsonify(
                            {
                                "error": "Please sign in to continue.",
                                "redirect": url_for("main.login_page"),
                            }
                        ),
                        401,
                    )
                return redirect(url_for("main.login_page"))

            if roles and user["role"] not in roles:
                logger.warning(
                    "Client route denied | user_id=%s role=%s path=%s",
                    user["id"],
                    user["role"],
                    request.path,
                )
                if api:
                    return (
                        jsonify({"error": "You do not have permission to do that."}),
                        403,
                    )
                return redirect(_home_for(user["role"]))

            return view(*args, **kwargs)

        return wrapper

    return decorator


def _proxy(method, path, **kwargs):
    """Forward a call to the API with the session token; return JSON."""
    data, status = _api().request(
        method, path, token=session.get("access_token"), **kwargs
    )

    if status == 401:
        # Token expired or invalid: end the session and send the user to login.
        logger.warning("API rejected the session token | path=%s", path)
        session.clear()
        data = {
            "error": "Your session has expired. Please sign in again.",
            "redirect": url_for("main.login_page"),
        }
    return jsonify(data), status


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
@main_bp.get("/")
def home():
    """Send visitors to their dashboard, or to the login page."""
    user = session.get("user")
    if user and session.get("access_token"):
        return redirect(_home_for(user["role"]))
    return redirect(url_for("main.login_page"))


@main_bp.get("/login")
def login_page():
    """Show the login form (skip it if already signed in)."""
    user = session.get("user")
    if user and session.get("access_token"):
        return redirect(_home_for(user["role"]))
    return render_template("login.html")


@main_bp.get("/register")
def register_page():
    """Show employee self-registration."""
    if session.get("user") and session.get("access_token"):
        return redirect(_home_for(session["user"]["role"]))
    return render_template("register.html")


@main_bp.get("/dashboard")
@login_required(ROLE_EMPLOYEE)
def employee_page():
    """Employee dashboard: summary, leave form and own requests."""
    return render_template("employee.html")


@main_bp.get("/admin")
@login_required(ROLE_ADMIN)
def admin_page():
    """Administrator dashboard: all requests, filters and decisions."""
    return render_template("admin.html")


# --------------------------------------------------------------------------
# Authentication (AJAX)
# --------------------------------------------------------------------------
@main_bp.post("/login")
def login():
    """Validate credentials with the API and start a server-side session."""
    payload = request.get_json(silent=True) or {}
    data, status = _api().request(
        "POST",
        "/api/auth/login",
        json={"email": payload.get("email"), "password": payload.get("password")},
    )

    if status != 200:
        logger.warning("Login rejected | api_status=%s", status)
        return (
            jsonify(
                {
                    "error": data.get("error", "Unable to sign in."),
                    "details": data.get("details"),
                }
            ),
            status,
        )

    user = data["user"]
    session.clear()  # Start from a clean session after authentication.
    session["access_token"] = data["access_token"]  # Stays on the server.
    session["user"] = {
        "id": user["id"],
        "full_name": user["full_name"],
        "role": user["role"],
    }
    logger.info("Session started | user_id=%s role=%s", user["id"], user["role"])

    # The token is deliberately NOT included in the response body.
    return jsonify({"user": session["user"], "redirect": _home_for(user["role"])})


@main_bp.post("/register")
def register_employee():
    """Create an Employee account through the API; role is never client supplied."""
    payload = request.get_json(silent=True) or {}
    data, status = _api().request(
        "POST", "/api/auth/register",
        json={key: payload.get(key) for key in ("full_name", "email", "password")},
    )
    return jsonify(data), status


@main_bp.post("/logout")
def logout():
    """Clear the session (CSRF-protected)."""
    user = session.get("user")
    session.clear()
    if user:
        logger.info("Session ended | user_id=%s", user["id"])
    return jsonify({"redirect": url_for("main.login_page")})


# --------------------------------------------------------------------------
# Leave data (AJAX -> REST API)
# --------------------------------------------------------------------------
@main_bp.get("/ajax/leaves")
@login_required(api=True)
def ajax_list_leaves():
    """List leave requests (the API scopes the result by role)."""
    return _proxy("GET", "/api/leaves", params=request.args.to_dict())


@main_bp.post("/ajax/leaves")
@login_required(ROLE_EMPLOYEE, api=True)
def ajax_create_leave():
    """Create a leave request."""
    return _proxy("POST", "/api/leaves", json=request.get_json(silent=True))


@main_bp.patch("/ajax/leaves/<int:leave_id>")
@login_required(ROLE_EMPLOYEE, api=True)
def ajax_update_leave(leave_id):
    """Edit a Pending leave request."""
    return _proxy(
        "PATCH", f"/api/leaves/{leave_id}", json=request.get_json(silent=True)
    )


@main_bp.delete("/ajax/leaves/<int:leave_id>")
@login_required(ROLE_EMPLOYEE, api=True)
def ajax_cancel_leave(leave_id):
    """Cancel a Pending leave request."""
    return _proxy("DELETE", f"/api/leaves/{leave_id}")


@main_bp.patch("/ajax/leaves/<int:leave_id>/decision")
@login_required(ROLE_ADMIN, api=True)
def ajax_decide_leave(leave_id):
    """Approve or reject a leave request."""
    return _proxy(
        "PATCH",
        f"/api/leaves/{leave_id}/decision",
        json=request.get_json(silent=True),
    )


@main_bp.get("/ajax/employees")
@login_required(ROLE_ADMIN, api=True)
def ajax_list_employees():
    """List employees for the admin filter dropdown."""
    return _proxy("GET", "/api/employees")


@main_bp.after_request
def add_security_headers(response):
    """Stop browsers caching authenticated pages (back button after logout)."""
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
