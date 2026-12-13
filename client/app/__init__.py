"""Application factory for the Flask client (UI) application."""

import logging

from flask import Flask, jsonify, request
from flask_session import Session
from flask_wtf.csrf import CSRFError, CSRFProtect
from werkzeug.exceptions import HTTPException

from app.api_client import ApiClient
from app.logging_config import configure_logging

csrf = CSRFProtect()
server_session = Session()
logger = logging.getLogger("leave_client.app")


def create_app(config_object="app.config.Config") -> Flask:
    """Create and configure the client application."""
    app = Flask(__name__)
    app.config.from_object(config_object)

    if not app.config["TESTING"] and not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "Missing required setting SECRET_KEY. "
            "Copy .env.example to .env and set a value."
        )

    configure_logging(app)
    csrf.init_app(app)
    server_session.init_app(app)

    # The API wrapper lives on the app so tests can swap in a fake.
    app.extensions["api_client"] = ApiClient(
        app.config["API_BASE_URL"], app.config["API_TIMEOUT_SECONDS"]
    )

    from app.routes import main_bp

    app.register_blueprint(main_bp)
    _register_error_handlers(app)

    logger.info(
        "Client started | testing=%s api_base_url=%s secure_cookie=%s",
        app.config["TESTING"],
        app.config["API_BASE_URL"],
        app.config["SESSION_COOKIE_SECURE"],
    )
    return app


def _register_error_handlers(app: Flask) -> None:
    """Return safe JSON errors for CSRF failures and unexpected exceptions."""

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        logger.warning("CSRF check failed | %s %s", request.method, request.path)
        return (
            jsonify({"error": "Your page has expired. Please refresh and try again."}),
            400,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            return error
        logger.exception("Unhandled exception | %s %s", request.method, request.path)
        return jsonify({"error": "An unexpected error occurred."}), 500
