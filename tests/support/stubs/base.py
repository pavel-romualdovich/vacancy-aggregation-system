"""Base class for test vacancy source stubs."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from vacancy_aggregator.core.models.source_vacancy_snapshot import (
        SourceVacancySnapshot,
    )


class _SnapshotIterator:
    """Async iterator that yields snapshots from a list."""

    def __init__(self, snapshots: list[SourceVacancySnapshot]) -> None:
        self._snapshots = snapshots
        self._index = 0

    def __aiter__(self) -> _SnapshotIterator:
        return self

    async def __anext__(self) -> SourceVacancySnapshot:
        if self._index >= len(self._snapshots):
            raise StopAsyncIteration
        value = self._snapshots[self._index]
        self._index += 1
        return value


class BaseVacancySourceStub:
    """Base for test vacancy source stubs.

    Subclasses must define ``source_key``.
    """

    source_key: str

    def __init__(self, snapshots: list[SourceVacancySnapshot]) -> None:
        for snapshot in snapshots:
            if snapshot.ref.source != type(self).source_key:
                msg = (
                    f"snapshot ref.source ({snapshot.ref.source!r}) "
                    f"does not match source_key ({self.source_key!r})"
                )
                raise ValueError(msg)
        self._snapshots = snapshots

    def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Return an async iterator over the stored snapshots."""
        return _SnapshotIterator(self._snapshots)
