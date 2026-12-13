"""Central logging configuration for the API.

* Console + rotating file output (``logs/api.log``, 1 MB x 5 backups).
* Never log passwords, hashes, tokens or secret keys.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
ROOT_LOGGER_NAME = "leave_api"


def configure_logging(app) -> None:
    """Configure the ``leave_api`` logger for the given Flask app."""
    logger = logging.getLogger(ROOT_LOGGER_NAME)
    logger.setLevel(app.config.get("LOG_LEVEL", "INFO"))

    # Avoid duplicate handlers when the app factory runs more than once.
    logger.handlers.clear()

    if app.config.get("TESTING"):
        # Let pytest's caplog capture records; skip files during tests.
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
        log_dir / "api.log", maxBytes=1_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
