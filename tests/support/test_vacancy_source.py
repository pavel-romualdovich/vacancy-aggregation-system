"""Test implementation of VacancySource protocol.

Returns pre-built snapshots — useful for testing the collection pipeline
without mocking or parsing fixtures.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from vacancy_aggregator.core.models.source_vacancy_snapshot import (
        SourceVacancySnapshot,
    )


class TestVacancySource:
    """Source that yields pre-built snapshots as-is."""

    source_key: ClassVar[str] = "test"

    def __init__(self, snapshots: list[SourceVacancySnapshot]) -> None:
        self._snapshots = snapshots

    async def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        for snapshot in self._snapshots:
            yield snapshot
