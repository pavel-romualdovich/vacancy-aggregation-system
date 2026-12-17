"""Tests for configuration source resolution."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from pydantic import ValidationError
from tests.support.config import (
    DefaultedAppSettings,
    OptionalAppSettings,
    RequiredAppSettings,
)

from vacancy_aggregator.config import AppSettings, LoggingSection

if TYPE_CHECKING:
    from pathlib import Path


def _prepare_sources(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    toml_present: bool,
    dotenv_present: bool,
    env_present: bool,
) -> None:
    if toml_present:
        (tmp_path / "config.toml").write_text(
            '[probe]\nvalue = "toml"\n',
            encoding="utf-8",
        )

    if dotenv_present:
        (tmp_path / ".env").write_text(
            "VACANCY_PROBE__VALUE=dotenv\n",
            encoding="utf-8",
        )

    if env_present:
        monkeypatch.setenv("VACANCY_PROBE__VALUE", "env")


@pytest.mark.parametrize(
    ("toml_present", "dotenv_present", "env_present", "expected"),
    [
        pytest.param(False, False, False, "default", id="defaults"),
        pytest.param(True, False, False, "toml", id="toml"),
        pytest.param(False, True, False, "dotenv", id="dotenv"),
        pytest.param(False, False, True, "env", id="env"),
        pytest.param(True, True, False, "dotenv", id="toml-dotenv"),
        pytest.param(True, False, True, "env", id="toml-env"),
        pytest.param(False, True, True, "env", id="dotenv-env"),
        pytest.param(True, True, True, "env", id="toml-dotenv-env"),
    ],
)
def test_resolves_defaulted_parameter(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    toml_present: bool,
    dotenv_present: bool,
    env_present: bool,
    expected: str,
) -> None:
    _prepare_sources(
        tmp_path,
        monkeypatch,
        toml_present=toml_present,
        dotenv_present=dotenv_present,
        env_present=env_present,
    )

    settings = DefaultedAppSettings()

    assert settings.probe.value == expected


@pytest.mark.parametrize(
    ("toml_present", "dotenv_present", "env_present", "expected"),
    [
        pytest.param(True, False, False, "toml", id="toml"),
        pytest.param(False, True, False, "dotenv", id="dotenv"),
        pytest.param(False, False, True, "env", id="env"),
        pytest.param(True, True, False, "dotenv", id="toml-dotenv"),
        pytest.param(True, False, True, "env", id="toml-env"),
        pytest.param(False, True, True, "env", id="dotenv-env"),
        pytest.param(True, True, True, "env", id="toml-dotenv-env"),
    ],
)
def test_resolves_required_parameter(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    toml_present: bool,
    dotenv_present: bool,
    env_present: bool,
    expected: str,
) -> None:
    _prepare_sources(
        tmp_path,
        monkeypatch,
        toml_present=toml_present,
        dotenv_present=dotenv_present,
        env_present=env_present,
    )

    settings = RequiredAppSettings()

    assert settings.probe.value == expected


def test_required_parameter_without_sources_fails() -> None:
    with pytest.raises(ValidationError, match="probe"):
        RequiredAppSettings()


def test_optional_parameter_defaults_to_none() -> None:
    settings = OptionalAppSettings()

    assert settings.probe.value is None


def test_merges_partial_sections_across_sources(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "config.toml").write_text(
        '[probe]\nvalue = "toml"\nother = "toml-other"\n',
        encoding="utf-8",
    )
    (tmp_path / ".env").write_text(
        "VACANCY_PROBE__OTHER=dotenv-other\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("VACANCY_PROBE__VALUE", "env")

    settings = DefaultedAppSettings()

    assert settings.probe.value == "env"
    assert settings.probe.other == "dotenv-other"


def test_default_root_loads_without_sources() -> None:
    assert AppSettings().logging == LoggingSection()


def test_loaded_settings_are_frozen() -> None:
    settings = DefaultedAppSettings()

    with pytest.raises(ValidationError):
        settings.probe.value = "changed"
