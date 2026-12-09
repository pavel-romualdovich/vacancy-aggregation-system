"""Domain services: deactivating source vacancies."""

from __future__ import annotations

from typing import TYPE_CHECKING

from vacancy_aggregator.core.services.resolver import refresh_canonical_vacancy

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime, timedelta

    from vacancy_aggregator.core.models.source_vacancy import SourceVacancy
    from vacancy_aggregator.core.ports.repository import VacancyRepository


async def deactivate_missing_source_vacancies(
    source_key: str,
    repository: VacancyRepository,
    now: datetime,
) -> None:
    """Deactivate vacancies missed by the last successful full collection.

    The selection bound is the stored ``last_successful_full_scan_at`` of the
    source. Only active vacancies last seen strictly before that moment are
    deactivated. ``now`` is not used for selection: it is the lifecycle
    moment at which affected canonical vacancies become inactive.

    Args:
        source_key: Source whose missing vacancies are deactivated.
        repository: Repository used for vacancies and source state.
        now: Moment of the lifecycle transition.
    """
    source_state = await repository.find_source_state(source_key)
    if source_state is None or source_state.last_successful_full_scan_at is None:
        return
    deactivated_source_vacancies = await repository.deactivate_source_vacancies(
        source_key,
        last_seen_before=source_state.last_successful_full_scan_at,
    )
    await _refresh_deactivated_canonical_vacancies(
        deactivated_source_vacancies,
        repository,
        inactive_since=now,
    )


async def deactivate_expired_source_vacancies(
    source_key: str,
    repository: VacancyRepository,
    now: datetime,
    inactive_after: timedelta,
) -> None:
    """Deactivate active vacancies whose time-to-live has expired.

    The selection bound is ``now - inactive_after``: a vacancy is expired
    when it was last seen strictly before that moment. ``now`` is also the
    lifecycle moment at which affected canonical vacancies become inactive.

    Args:
        source_key: Source whose expired vacancies are deactivated.
        repository: Repository used for vacancies.
        now: Moment used to evaluate expiry and the lifecycle transition.
        inactive_after: Time-to-live after the last observation.
    """
    deactivated_source_vacancies = await repository.deactivate_source_vacancies(
        source_key, last_seen_before=now - inactive_after
    )
    await _refresh_deactivated_canonical_vacancies(
        deactivated_source_vacancies,
        repository,
        inactive_since=now,
    )


async def _refresh_deactivated_canonical_vacancies(
    deactivated_source_vacancies: Sequence[SourceVacancy],
    repository: VacancyRepository,
    *,
    inactive_since: datetime,
) -> None:
    """Refresh each canonical vacancy affected by deactivation exactly once.

    ``inactive_since`` is passed to the canonical refresh as the current
    lifecycle moment. It is independent of the repository selection bound.
    """
    canonical_ids = {
        source_vacancy.canonical_id
        for source_vacancy in deactivated_source_vacancies
        if source_vacancy.canonical_id is not None
    }
    for canonical_id in canonical_ids:
        await refresh_canonical_vacancy(
            canonical_id,
            repository,
            now=inactive_since,
        )
