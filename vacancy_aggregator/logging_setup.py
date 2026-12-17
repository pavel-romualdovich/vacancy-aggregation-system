"""Logging infrastructure setup."""

from __future__ import annotations

import json
import logging
import sys
import time
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

from vacancy_aggregator.config.logging import (
    ConsoleSinkSettings,
    FileSinkSettings,
    LogFormat,
    LoggingSection,
    LogLevel,
    LogStream,
)

_TEXT_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_TEXT_DATE_FORMAT = "%Y-%m-%d %H:%M:%SZ"

_STANDARD_RECORD_ATTRS = frozenset(logging.makeLogRecord({}).__dict__) | {
    "asctime",
    "message",
}


class JsonFormatter(logging.Formatter):
    """Format log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        """Format a log record as JSON.

        Args:
            record: Log record to format.

        Returns:
            Single-line JSON representation of the record.
        """
        payload: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "process": record.process,
            "thread": record.thread,
        }
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        if record.stack_info:
            payload["stack_info"] = self.formatStack(record.stack_info)
        extra = {
            key: value
            for key, value in record.__dict__.items()
            if key not in _STANDARD_RECORD_ATTRS
        }
        if extra:
            payload["extra"] = extra
        return json.dumps(payload, ensure_ascii=False, default=str)


def _to_logging_level(level: LogLevel) -> int:
    """Convert a configured level to its standard library value."""
    return logging.getLevelNamesMapping()[level.value]


def _build_formatter(output_format: LogFormat) -> logging.Formatter:
    """Create a formatter for the configured output format."""
    if output_format is LogFormat.JSON:
        return JsonFormatter()
    formatter = logging.Formatter(fmt=_TEXT_FORMAT, datefmt=_TEXT_DATE_FORMAT)
    formatter.converter = time.gmtime
    return formatter


def _configure_handler(
    handler: logging.Handler,
    level: LogLevel,
    output_format: LogFormat,
) -> None:
    """Apply level and formatter settings to a handler."""
    handler.setLevel(_to_logging_level(level))
    handler.setFormatter(_build_formatter(output_format))


def _preserve_log_suffix(default_name: str) -> str:
    """Keep the .log extension on rotated file names."""
    path = Path(default_name)
    stem, separator, index = path.name.rpartition(".")
    if separator and index.isdigit() and stem.endswith(".log"):
        return str(path.with_name(f"{stem.removesuffix('.log')}.{index}.log"))
    return default_name


def _build_console_handler(settings: ConsoleSinkSettings) -> logging.Handler:
    """Create a handler writing to the configured standard stream."""
    stream = sys.stdout if settings.stream is LogStream.STDOUT else sys.stderr
    handler = logging.StreamHandler(stream)
    _configure_handler(handler, settings.level, settings.format)
    return handler


def _build_file_handler(settings: FileSinkSettings) -> logging.Handler:
    """Create a size-rotated file handler."""
    settings.directory.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        filename=settings.directory / settings.filename,
        maxBytes=settings.max_bytes,
        backupCount=settings.backup_count,
        encoding=settings.encoding,
    )
    handler.namer = _preserve_log_suffix
    _configure_handler(handler, settings.level, settings.format)
    return handler


def setup_logging(settings: LoggingSection) -> None:
    """Configure the root logger from application settings.

    Args:
        settings: Logging configuration section.
    """
    handlers: list[logging.Handler] = []
    handler_levels: list[int] = []

    if settings.console.enabled:
        console_handler = _build_console_handler(settings.console)
        handlers.append(console_handler)
        handler_levels.append(console_handler.level)

    if settings.file.enabled:
        file_handler = _build_file_handler(settings.file)
        handlers.append(file_handler)
        handler_levels.append(file_handler.level)

    root = logging.getLogger()
    for existing in root.handlers[:]:
        root.removeHandler(existing)
        existing.close()

    if not handlers:
        root.setLevel(logging.WARNING)
        root.addHandler(logging.NullHandler())
        return

    root.setLevel(min(handler_levels))
    for handler in handlers:
        root.addHandler(handler)
