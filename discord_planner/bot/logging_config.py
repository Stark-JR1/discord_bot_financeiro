from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler

from bot.config import BASE_DIR, get_settings
from bot.utils.correlation import get_correlation_id


class CorrelationFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = get_correlation_id()
        return True


def configure_logging() -> None:
    settings = get_settings()
    logs_dir = BASE_DIR / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(correlation_id)s | %(message)s"
    )
    correlation_filter = CorrelationFilter()

    root = logging.getLogger()
    root.setLevel(settings.log_level)

    if root.handlers:
        return

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.addFilter(correlation_filter)

    app_file = RotatingFileHandler(
        logs_dir / "app.log",
        maxBytes=2_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    app_file.setFormatter(formatter)
    app_file.addFilter(correlation_filter)

    error_file = RotatingFileHandler(
        logs_dir / "error.log",
        maxBytes=2_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    error_file.setLevel(logging.ERROR)
    error_file.setFormatter(formatter)
    error_file.addFilter(correlation_filter)

    root.addHandler(console)
    root.addHandler(app_file)
    root.addHandler(error_file)
