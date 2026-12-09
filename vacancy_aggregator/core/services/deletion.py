"""Domain service: deleting canonical vacancies after the retention period."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime, timedelta

    from vacancy_aggregator.core.ports.repository import VacancyRepository


async def delete_expired_canonical_vacancies(
    repository: VacancyRepository,
    now: datetime,
    retention: timedelta,
) -> None:
    """Delete canonical vacancies inactive for longer than the retention.

    The selection bound is ``now - retention``: a vacancy is expired when it
    became inactive strictly before that moment. Active canonical vacancies
    have no inactive marker and are never deleted. Linked source vacancies
    are deleted together with their canonical vacancy.

    Args:
        repository: Repository used for canonical and source vacancies.
        now: Moment used to evaluate expiry.
        retention: Time an inactive vacancy is kept before deletion.
    """
    await repository.delete_inactive_canonical_vacancies(
        inactive_since_before=now - retention
    )
