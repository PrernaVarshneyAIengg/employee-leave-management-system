"""Application factory for the Leave Management REST API."""

import logging

from flask import Flask

from app.cli import register_cli
from app.extensions import cache, db, jwt, migrate
from app.utils.errors import register_error_handlers
from app.utils.logging_config import configure_logging

logger = logging.getLogger("leave_api.app")

REQUIRED_SECRETS = ("SECRET_KEY", "JWT_SECRET_KEY")


def _check_required_settings(app: Flask) -> None:
    """Fail fast when a required secret is missing from the environment."""
    if app.config.get("TESTING"):
        return
    for key in REQUIRED_SECRETS:
        if not app.config.get(key):
            raise RuntimeError(
                f"Missing required setting {key}. "
                "Copy .env.example to .env and set a value."
            )


def create_app(config_object="app.config.Config") -> Flask:
    """Create and configure the Flask API application."""
    app = Flask(__name__)
    app.config.from_object(config_object)

    _check_required_settings(app)
    configure_logging(app)

    # Bind extensions to this app instance.
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cache.init_app(app)

    # Import models so Flask-Migrate / create_all can see every table.
    from app import models  # noqa: F401

    register_error_handlers(app)

    from app.routes.auth import auth_bp
    from app.routes.employees import employees_bp
    from app.routes.leaves import leaves_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(leaves_bp)
    app.register_blueprint(employees_bp)

    register_cli(app)

    # Lifecycle log: never include secrets or credentials.
    logger.info(
        "API started | testing=%s db_dialect=%s cache=%s ttl=%ss token_ttl=%s",
        app.config["TESTING"],
        app.config["SQLALCHEMY_DATABASE_URI"].split(":", 1)[0],
        app.config["CACHE_TYPE"],
        app.config["CACHE_DEFAULT_TIMEOUT"],
        app.config["JWT_ACCESS_TOKEN_EXPIRES"],
    )
    return app
