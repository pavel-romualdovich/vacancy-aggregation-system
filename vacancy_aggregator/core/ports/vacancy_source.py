"""Port: vacancy source protocol."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Protocol

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from vacancy_aggregator.core.models.source_vacancy_snapshot import (
        SourceVacancySnapshot,
    )


class VacancySource(Protocol):
    """A source that collects vacancy snapshots.

    Every source instance shares the same ``source_key`` — the identifier
    is a class-wide constant. Changing it would break the link to all
    persisted records, so it must never change during the source lifetime.
    """

    source_key: ClassVar[str]

    async def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Collect and yield vacancy snapshots."""
        ...
