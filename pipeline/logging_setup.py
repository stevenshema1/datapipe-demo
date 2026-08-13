from __future__ import annotations

"""Logging configuration for the datapipe package.

Provides ``setup_logging`` for full configuration and a module-level
``logger`` instance used across the pipeline.
"""

import logging
import logging.handlers
import os
import sys
from typing import TextIO


_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
_LOG_LEVELS = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


def setup_logging(
    level: str = "INFO",
    stream: TextIO | None = None,
    log_file: str | None = None,
    max_bytes: int = 5 * 1024 * 1024,
    backup_count: int = 3,
    module_levels: dict[str, str] | None = None,
) -> logging.Logger:
    """Configure and return the ``datapipe`` root logger.

    Args:
        level: Minimum log level for the stream handler (default ``"INFO"``).
        stream: Output stream (defaults to ``sys.stderr``).
        log_file: Optional path to a rotating log file.
        max_bytes: Maximum size in bytes before log rotation (default 5 MB).
        backup_count: Number of rotated backup files to keep (default 3).
        module_levels: Mapping of module names to override log levels.

    Returns:
        The configured ``datapipe`` logger instance.
    """
    logger = logging.getLogger("datapipe")
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        logger.handlers.clear()

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    stream_handler = logging.StreamHandler(stream or sys.stderr)
    stream_handler.setLevel(_LOG_LEVELS.get(level.upper(), logging.INFO))
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    if log_file:
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        file_handler = logging.handlers.RotatingFileHandler(
            log_file, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    if module_levels:
        for mod, lvl in module_levels.items():
            logging.getLogger(mod).setLevel(_LOG_LEVELS.get(lvl.upper(), logging.INFO))

    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a child logger under the ``datapipe`` namespace.

    Args:
        name: Sub-namespace for the logger (e.g. ``"ingest"``).
              If ``None``, returns the root ``datapipe`` logger.

    Returns:
        A ``logging.Logger`` instance.
    """
    return logging.getLogger(f"datapipe.{name}") if name else logging.getLogger("datapipe")


logger = setup_logging()
