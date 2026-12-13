"""Settings models used by configuration tests."""

from __future__ import annotations

from pydantic import Field, SecretStr

from vacancy_aggregator.config import AppSettings, BaseSection


class DefaultedSection(BaseSection):
    value: str = "default"
    other: str = "other-default"


class RequiredSection(BaseSection):
    value: str


class IntSection(BaseSection):
    value: int = 1


class OptionalSection(BaseSection):
    value: str | None = None


class ListSection(BaseSection):
    values: list[int] = Field(default_factory=list)


class InvalidDefaultSection(BaseSection):
    value: int = Field(default="bad")


class SecretSection(BaseSection):
    token: SecretStr = Field(min_length=1)


class DefaultedAppSettings(AppSettings):
    probe: DefaultedSection = Field(default_factory=DefaultedSection)


class RequiredAppSettings(AppSettings):
    probe: RequiredSection


class IntAppSettings(AppSettings):
    probe: IntSection = Field(default_factory=IntSection)


class OptionalAppSettings(AppSettings):
    probe: OptionalSection = Field(default_factory=OptionalSection)


class ListAppSettings(AppSettings):
    probe: ListSection = Field(default_factory=ListSection)


class InvalidDefaultAppSettings(AppSettings):
    probe: InvalidDefaultSection = Field(default_factory=InvalidDefaultSection)


class SecretAppSettings(AppSettings):
    probe: SecretSection
