"""Logging configuration utilities."""
from __future__ import annotations

import json
import logging
import logging.config
from pathlib import Path
from typing import Optional

from botv2.config import LoggingSettings


def configure_logging(settings: LoggingSettings) -> None:
    """Configure logging using settings."""

    settings.log_dir.mkdir(parents=True, exist_ok=True)
    if settings.json_format:
        formatter = {
            "()": "pythonjsonlogger.jsonlogger.JsonFormatter",
            "fmt": "%(asctime)s %(name)s %(levelname)s %(message)s",
        }
    else:
        formatter = {
            "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        }

    handlers = {
        "console": {
            "class": "logging.StreamHandler",
            "level": settings.level,
            "formatter": "standard",
        },
        "file": {
            "class": "logging.handlers.TimedRotatingFileHandler",
            "level": settings.level,
            "formatter": "standard",
            "filename": str(settings.log_dir / "botv2.log"),
            "when": "midnight",
            "backupCount": 7,
        },
    }

    if settings.enable_remote and settings.remote_url:
        handlers["remote"] = {
            "class": "logging.handlers.HTTPHandler",
            "level": settings.level,
            "formatter": "standard",
            "host": settings.remote_url,
            "url": "/logs",
            "method": "POST",
        }

    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {"standard": formatter},
        "handlers": handlers,
        "root": {
            "level": settings.level,
            "handlers": list(handlers),
        },
    }

    logging.config.dictConfig(logging_config)


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Return a logger instance."""

    return logging.getLogger(name)
