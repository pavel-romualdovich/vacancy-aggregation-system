"""Ports: vacancy sources and their collection capabilities."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from datetime import datetime

    from vacancy_aggregator.core.models.source_vacancy_snapshot import (
        SourceVacancySnapshot,
    )


class VacancySource(Protocol):
    """Common part shared by every vacancy source.

    ``source_key`` is a stable identifier of the source: it links collected
    vacancies to the source state stored in the repository.
    """

    source_key: str


class FullVacancySource(VacancySource, Protocol):
    """A source that can provide its complete current vacancy set."""

    def fetch_all_snapshots(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Yield a snapshot for every vacancy currently exposed by the source."""
        ...


class IncrementalVacancySource(VacancySource, Protocol):
    """A source that can provide vacancies changed since a point in time."""

    def fetch_incremental_snapshots(
        self, since: datetime
    ) -> AsyncIterator[SourceVacancySnapshot]:
        """Yield snapshots of vacancies created or changed since ``since``.

        The boundary is inclusive: changes at ``since`` are returned. The
        source applies ``since`` on its own side according to its API
        capabilities; the caller passes it through unchanged.
        """
        ...
