"""Port: vacancy source protocol."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from vacancy_aggregator.core.models.source_vacancy_snapshot import (
        SourceVacancySnapshot,
    )


class VacancySource(Protocol):
    """A source that collects vacancy snapshots.

    Every source instance shares the same ``source_key``.
    """

    source_key: str

    def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Collect and yield vacancy snapshots."""
        ...
