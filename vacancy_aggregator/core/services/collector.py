"""Domain services: full and incremental vacancy collection."""

from __future__ import annotations

from typing import TYPE_CHECKING

from vacancy_aggregator.core.models.enums import FullCollectionStatus
from vacancy_aggregator.core.models.source_state import SourceState
from vacancy_aggregator.core.services.resolver import resolve_vacancy_snapshot

if TYPE_CHECKING:
    from datetime import datetime

    from vacancy_aggregator.core.ports.repository import VacancyRepository
    from vacancy_aggregator.core.ports.vacancy_source import (
        FullVacancySource,
        IncrementalVacancySource,
    )


async def collect_all_vacancies(
    source: FullVacancySource,
    repository: VacancyRepository,
    now: datetime,
) -> FullCollectionStatus:
    """Collect the complete vacancy set of a source.

    Snapshots are processed sequentially through the resolver. The last
    successful full scan time is saved only after the whole iterator has
    finished normally and every snapshot has been processed.

    Args:
        source: Source providing a complete snapshot set.
        repository: Repository used for vacancies and source state.
        now: Moment of the successful full collection.

    Returns:
        ``FullCollectionStatus.SUCCEEDED`` only when the complete run
        succeeded, otherwise ``FullCollectionStatus.FAILED``.
    """
    failed = False
    try:
        async for snapshot in source.fetch_all_snapshots():
            try:
                await resolve_vacancy_snapshot(snapshot, repository)
            except Exception:
                failed = True
    except Exception:
        failed = True

    if failed:
        return FullCollectionStatus.FAILED

    try:
        await repository.save_source_state(
            SourceState(
                source_key=source.source_key,
                last_successful_full_scan_at=now,
            )
        )
    except Exception:
        return FullCollectionStatus.FAILED

    return FullCollectionStatus.SUCCEEDED


async def collect_incremental_vacancies(
    source: IncrementalVacancySource,
    repository: VacancyRepository,
    since: datetime,
) -> None:
    """Collect vacancies created or changed since a point in time.

    ``since`` is passed to the source unchanged and defines its selection
    boundary. The resolver takes the observation time from each snapshot.
    The source state is not modified: an incremental run neither marks the
    full collection as successful nor permits missing-vacancy deactivation.

    Errors from the source or the resolver are not suppressed.

    Args:
        source: Source providing an incremental snapshot set.
        repository: Repository used for vacancies.
        since: Inclusive lower bound of changes selected by the source.
    """
    first_error: Exception | None = None
    try:
        async for snapshot in source.fetch_incremental_snapshots(since):
            try:
                await resolve_vacancy_snapshot(snapshot, repository)
            except Exception as error:
                # TODO: add error handling here
                if first_error is None:
                    first_error = error
    except Exception as error:
        if first_error is None:
            first_error = error

    if first_error is not None:
        raise first_error
