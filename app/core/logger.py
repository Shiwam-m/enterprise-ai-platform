import logging
from logging.handlers import RotatingFileHandler
from app.core.config import settings
from app.observability.context import RequestIdFilter


def setup_logger(name: str = "app") -> logging.Logger:
    """Configure console and rotating-file logging for the application namespace."""
    target_logger = logging.getLogger(name)

    if target_logger.handlers:
        return target_logger

    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    target_logger.setLevel(level)
    target_logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s | %(name)s | %(levelname)s | [req=%(request_id)s] | %(message)s"
    )
    req_filter = RequestIdFilter()

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.addFilter(req_filter)

    file_handler = RotatingFileHandler(
        settings.LOG_FILE,
        maxBytes=5_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(req_filter)

    target_logger.addHandler(console_handler)
    target_logger.addHandler(file_handler)

    return target_logger


def get_logger(name: str) -> logging.Logger:
    """Return a module logger under the configured 'app' logging hierarchy."""
    setup_logger("app")
    return logging.getLogger(name)


logger = setup_logger("app")
