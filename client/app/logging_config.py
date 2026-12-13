"""Logging configuration for the client application.

Never log passwords, tokens, session cookies or SECRET_KEY values.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
ROOT_LOGGER_NAME = "leave_client"


def configure_logging(app) -> None:
    """Configure console + rotating file logging for the client."""
    logger = logging.getLogger(ROOT_LOGGER_NAME)
    logger.setLevel(app.config.get("LOG_LEVEL", "INFO"))
    logger.handlers.clear()

    if app.config.get("TESTING"):
        logger.propagate = True
        return

    logger.propagate = False
    formatter = logging.Formatter(LOG_FORMAT)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    log_dir = Path(app.config["LOG_DIR"])
    log_dir.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        log_dir / "client.log", maxBytes=1_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
