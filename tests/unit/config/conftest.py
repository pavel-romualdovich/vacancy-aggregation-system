"""Shared fixtures for configuration tests."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _isolate_configuration(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PYDANTIC_SETTINGS_DEBUG", raising=False)
    for name in tuple(os.environ):
        if name.startswith("VACANCY_"):
            monkeypatch.delenv(name, raising=False)
