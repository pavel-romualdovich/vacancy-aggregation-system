"""Logging configuration section."""

from __future__ import annotations

import codecs
from enum import StrEnum
from pathlib import Path

from pydantic import Field, field_validator

from vacancy_aggregator.config.base import BaseSection


class LogLevel(StrEnum):
    """Supported logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogFormat(StrEnum):
    """Supported log output formats."""

    TEXT = "text"
    JSON = "json"


class LogStream(StrEnum):
    """Supported standard output streams."""

    STDOUT = "stdout"
    STDERR = "stderr"


class SinkSettings(BaseSection):
    """Common settings for a log output."""

    enabled: bool = True
    level: LogLevel = LogLevel.INFO
    format: LogFormat = LogFormat.TEXT


class ConsoleSinkSettings(SinkSettings):
    """Settings for logging to a standard stream."""

    stream: LogStream = LogStream.STDERR


class FileSinkSettings(SinkSettings):
    """Settings for logging to a size-rotated file."""

    enabled: bool = False
    directory: Path = Path("logs")
    filename: str = "app.log"
    max_bytes: int = Field(default=10 * 1024 * 1024, gt=0)
    backup_count: int = Field(default=5, ge=1)
    encoding: str = "utf-8"

    @field_validator("filename")
    @classmethod
    def _validate_filename(cls, value: str) -> str:
        """Ensure the log file stays in its directory and has a .log suffix."""
        if not value or value in {".", ".."} or "/" in value or "\\" in value:
            raise ValueError("filename must be a plain file name")
        if value == ".log" or not value.endswith(".log"):
            raise ValueError("filename must have a .log extension")
        return value

    @field_validator("encoding")
    @classmethod
    def _validate_encoding(cls, value: str) -> str:
        """Ensure the configured encoding is supported by Python."""
        try:
            codecs.lookup(value)
        except LookupError as exc:
            raise ValueError("unknown encoding") from exc
        return value


class LoggingSection(BaseSection):
    """Logging configuration."""

    console: ConsoleSinkSettings = Field(default_factory=ConsoleSinkSettings)
    file: FileSinkSettings = Field(default_factory=FileSinkSettings)
