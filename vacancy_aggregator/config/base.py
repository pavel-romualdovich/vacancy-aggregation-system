"""Base models for application configuration sections."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class BaseSection(BaseModel):
    """Base model for an isolated configuration section."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        hide_input_in_errors=True,
        validate_default=True,
    )
