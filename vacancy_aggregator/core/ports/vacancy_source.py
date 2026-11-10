"""Port: vacancy source protocol."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from vacancy_aggregator.core.models.source_vacancy_snapshot import (
        SourceVacancySnapshot,
    )


class VacancySource(Protocol):
    """Vacancy source contract that collects vacancy snapshots."""

    @property
    def source_key(self) -> str:
        """Unique source identifier within the system."""
        ...

    async def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Collect and yield vacancy snapshots."""
        ...
