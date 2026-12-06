"""Small, privacy-conscious rotating log for desktop troubleshooting."""
from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path


LOGGER_NAME = "hwdiag"
MAX_LOG_BYTES = 1_000_000
BACKUP_COUNT = 3


def configure_logging(log_directory: Path | None = None) -> Path | None:
    """Configure one rotating local log; logging failure never blocks startup."""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if any(getattr(handler, "_hwdiag_file_handler", False) for handler in logger.handlers):
        for handler in logger.handlers:
            if getattr(handler, "_hwdiag_file_handler", False):
                return Path(handler.baseFilename)

    directory = log_directory or (
        Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SpooferDiagnostics" / "logs"
    )
    try:
        directory.mkdir(parents=True, exist_ok=True)
        log_path = directory / "app.log"
        handler = RotatingFileHandler(
            log_path, maxBytes=MAX_LOG_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8"
        )
        handler._hwdiag_file_handler = True  # type: ignore[attr-defined]
        handler.setFormatter(logging.Formatter(
            "%(asctime)s %(levelname)s %(threadName)s %(name)s: %(message)s"
        ))
        logger.addHandler(handler)
        return log_path
    except OSError:
        # The app must remain usable even on locked-down or read-only profiles.
        if not logger.handlers:
            logger.addHandler(logging.NullHandler())
        return None
