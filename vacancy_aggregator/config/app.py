"""Application settings root."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import Field
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from vacancy_aggregator.config.logging import LoggingSection

if TYPE_CHECKING:
    from pydantic_settings import PydanticBaseSettingsSource


class AppSettings(BaseSettings):
    """Root application settings.

    Source priority: environment, ``.env``, TOML, field defaults.

    ``.env`` is intended for local development only. Keys that do not map
    to declared fields are ignored. Secrets must come from the environment
    or ``.env`` and be declared as ``SecretStr`` fields.
    """

    model_config = SettingsConfigDict(
        extra="forbid",
        frozen=True,
        hide_input_in_errors=True,
        validate_default=True,
        env_prefix="VACANCY_",
        env_nested_delimiter="__",
        env_file=".env",
        env_file_encoding="utf-8",
        dotenv_filtering="only_existing",
        toml_file="config.toml",
    )

    logging: LoggingSection = Field(default_factory=LoggingSection)

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Assemble sources in descending priority order."""
        del file_secret_settings

        return (
            init_settings,
            env_settings,
            dotenv_settings,
            TomlConfigSettingsSource(settings_cls),
        )
