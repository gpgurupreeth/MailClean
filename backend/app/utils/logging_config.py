"""
Logging Configuration
Sets up structured logging for the application.
"""

import logging
import logging.handlers
from app.config import settings


def configure_logging():
    """
    Configure application logging.
    
    Sets up logging format and level from application settings.
    Avoids logging full email lists or sensitive data.
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.LOG_LEVEL, logging.INFO))

    if not root_logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(settings.LOG_FORMAT)
        handler.setFormatter(formatter)
        root_logger.addHandler(handler)

    # Suppress noisy third-party loggers
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("multipart").setLevel(logging.WARNING)

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a named logger for a module.
    
    Usage:
        logger = get_logger(__name__)
        logger.info("Processing started")
    """
    return logging.getLogger(name)
