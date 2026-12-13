"""Tests for configuration source parsing and errors."""

from __future__ import annotations

from tomllib import TOMLDecodeError
from typing import TYPE_CHECKING

import pytest
from pydantic import ValidationError
from pydantic_settings import SettingsError
from tests.support.config import (
    DefaultedAppSettings,
    IntAppSettings,
    InvalidDefaultAppSettings,
    ListAppSettings,
    SecretAppSettings,
)

if TYPE_CHECKING:
    from pathlib import Path


def test_invalid_default_fails() -> None:
    with pytest.raises(ValidationError, match="valid integer"):
        InvalidDefaultAppSettings()


def test_malformed_toml_fails(tmp_path: Path) -> None:
    (tmp_path / "config.toml").write_text("[probe\n", encoding="utf-8")

    with pytest.raises(TOMLDecodeError):
        DefaultedAppSettings()


def test_unknown_toml_key_fails(tmp_path: Path) -> None:
    (tmp_path / "config.toml").write_text(
        '[probe]\nvalue = "toml"\nunknown = 1\n',
        encoding="utf-8",
    )

    with pytest.raises(ValidationError, match="unknown"):
        DefaultedAppSettings()


def test_wrong_toml_type_fails(tmp_path: Path) -> None:
    (tmp_path / "config.toml").write_text(
        '[probe]\nvalue = "not-int"\n',
        encoding="utf-8",
    )

    with pytest.raises(ValidationError, match=r"probe\.value"):
        IntAppSettings()


def test_wrong_env_type_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VACANCY_PROBE__VALUE", "not-int")

    with pytest.raises(ValidationError, match=r"probe\.value"):
        IntAppSettings()


def test_invalid_json_env_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VACANCY_PROBE__VALUES", "1,2,3")

    with pytest.raises(SettingsError):
        ListAppSettings()


def test_empty_env_value_is_preserved(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VACANCY_PROBE__VALUE", "")

    settings = DefaultedAppSettings()

    assert settings.probe.value == ""


def test_unknown_env_key_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VACANCY_PROBE__UNKNOWN", "value")

    with pytest.raises(ValidationError, match="unknown"):
        DefaultedAppSettings()


def test_wrong_dotenv_type_fails(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "VACANCY_PROBE__VALUE=not-int\n",
        encoding="utf-8",
    )

    with pytest.raises(ValidationError, match=r"probe\.value"):
        IntAppSettings()


def test_invalid_json_dotenv_fails(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "VACANCY_PROBE__VALUES=1,2,3\n",
        encoding="utf-8",
    )

    with pytest.raises(SettingsError):
        ListAppSettings()


def test_empty_dotenv_value_is_preserved(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "VACANCY_PROBE__VALUE=\n",
        encoding="utf-8",
    )

    settings = DefaultedAppSettings()

    assert settings.probe.value == ""


def test_unknown_nested_dotenv_key_fails(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "VACANCY_PROBE__UNKNOWN=value\n",
        encoding="utf-8",
    )

    with pytest.raises(ValidationError, match="unknown"):
        DefaultedAppSettings()


def test_unrelated_dotenv_key_is_ignored(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("UNRELATED=value\n", encoding="utf-8")

    settings = DefaultedAppSettings()

    assert settings.probe.value == "default"


def test_unknown_prefixed_dotenv_key_is_ignored(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text("VACANCY_UNKNOWN=value\n", encoding="utf-8")

    settings = DefaultedAppSettings()

    assert settings.probe.value == "default"


def test_dotenv_secret_is_masked(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "VACANCY_PROBE__TOKEN=super-secret\n",
        encoding="utf-8",
    )

    settings = SecretAppSettings()

    assert settings.probe.token.get_secret_value() == "super-secret"
    assert "super-secret" not in repr(settings)
    assert "super-secret" not in str(settings.model_dump())
    assert "super-secret" not in settings.model_dump_json()


def test_empty_dotenv_secret_fails(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(
        "VACANCY_PROBE__TOKEN=\n",
        encoding="utf-8",
    )

    with pytest.raises(ValidationError, match=r"probe\.token"):
        SecretAppSettings()
