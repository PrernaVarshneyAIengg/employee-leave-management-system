"""Custom API exceptions and centralised JSON error handling."""

import logging

from flask import jsonify, request
from werkzeug.exceptions import HTTPException

from app.extensions import jwt

logger = logging.getLogger("leave_api.errors")


class APIError(Exception):
    """Base class for errors that are safe to show to API clients."""

    status_code = 500
    default_message = "An unexpected error occurred."

    def __init__(self, message=None, details=None):
        super().__init__(message or self.default_message)
        self.message = message or self.default_message
        self.details = details


class ValidationError(APIError):
    """Input is missing or invalid (HTTP 400)."""

    status_code = 400
    default_message = "Validation failed."


class AuthenticationError(APIError):
    """Missing, invalid or expired credentials (HTTP 401)."""

    status_code = 401
    default_message = "Authentication required."


class ForbiddenError(APIError):
    """Authenticated but not allowed to perform the action (HTTP 403)."""

    status_code = 403
    default_message = "You do not have permission to perform this action."


class NotFoundError(APIError):
    """Resource does not exist or is not visible to the caller (HTTP 404)."""

    status_code = 404
    default_message = "Resource not found."


class ConflictError(APIError):
    """Action conflicts with the current state of the resource (HTTP 409)."""

    status_code = 409
    default_message = "The request conflicts with the current state."


def _error_response(message, status_code, details=None):
    """Build the standard JSON error body."""
    body = {"error": message}
    if details:
        body["details"] = details
    return jsonify(body), status_code


def register_error_handlers(app):
    """Attach JSON error handlers and JWT error callbacks to the app."""

    @app.errorhandler(APIError)
    def handle_api_error(error):
        return _error_response(error.message, error.status_code, error.details)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return _error_response(error.description, error.code)

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # Full stack trace goes to the log; the client only sees a safe message.
        logger.exception("Unhandled exception | %s %s", request.method, request.path)
        return _error_response("An unexpected error occurred.", 500)

    # --- JWT callbacks: always answer with a consistent 401 JSON body ------
    @jwt.expired_token_loader
    def handle_expired_token(jwt_header, jwt_payload):
        logger.warning("Expired token presented | path=%s", request.path)
        return _error_response("Your session has expired. Please sign in again.", 401)

    @jwt.invalid_token_loader
    def handle_invalid_token(reason):
        logger.warning("Invalid token presented | path=%s", request.path)
        return _error_response("Invalid authentication token.", 401)

    @jwt.unauthorized_loader
    def handle_missing_token(reason):
        logger.warning("Missing token | path=%s", request.path)
        return _error_response("Authentication required.", 401)
