"""Contract: atomic deactivation of source vacancies by last seen date."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from typing import TYPE_CHECKING

from tests.support.builders import LAST_SEEN_AT, make_source_vacancy

from vacancy_aggregator.core.models import SourceRef

if TYPE_CHECKING:
    from vacancy_aggregator.core.ports import VacancyRepository


async def test_deactivates_and_returns_only_matching_vacancies(
    repository: VacancyRepository,
) -> None:
    bound = LAST_SEEN_AT
    stale = make_source_vacancy(
        ref=SourceRef("hh", "stale"),
        last_seen_at=bound - timedelta(days=1),
    )
    inactive = make_source_vacancy(
        ref=SourceRef("hh", "inactive"),
        last_seen_at=bound - timedelta(days=1),
        is_active=False,
    )
    at_bound = make_source_vacancy(
        ref=SourceRef("hh", "at-bound"),
        last_seen_at=bound,
    )
    after_bound = make_source_vacancy(
        ref=SourceRef("hh", "after-bound"),
        last_seen_at=bound + timedelta(days=1),
    )
    other_source = make_source_vacancy(
        ref=SourceRef("habr", "stale"),
        last_seen_at=bound - timedelta(days=1),
    )
    for source in (stale, inactive, at_bound, after_bound, other_source):
        await repository.save_source_vacancy(source)

    deactivated = list(
        await repository.deactivate_source_vacancies("hh", last_seen_before=bound)
    )

    assert deactivated == [replace(stale, is_active=False)]
    assert await repository.find_source_vacancy(stale.ref) == deactivated[0]
    assert await repository.find_source_vacancy(inactive.ref) == inactive
    assert await repository.find_source_vacancy(at_bound.ref) == at_bound
    assert await repository.find_source_vacancy(after_bound.ref) == after_bound
    assert await repository.find_source_vacancy(other_source.ref) == other_source


async def test_repeated_deactivation_returns_nothing(
    repository: VacancyRepository,
) -> None:
    stale = make_source_vacancy(last_seen_at=LAST_SEEN_AT - timedelta(days=1))
    await repository.save_source_vacancy(stale)

    first = list(
        await repository.deactivate_source_vacancies(
            "hh", last_seen_before=LAST_SEEN_AT
        )
    )
    second = list(
        await repository.deactivate_source_vacancies(
            "hh", last_seen_before=LAST_SEEN_AT
        )
    )

    assert first == [replace(stale, is_active=False)]
    assert second == []


async def test_returns_empty_when_nothing_matches(
    repository: VacancyRepository,
) -> None:
    fresh = make_source_vacancy(last_seen_at=LAST_SEEN_AT)
    await repository.save_source_vacancy(fresh)

    deactivated = await repository.deactivate_source_vacancies(
        "hh", last_seen_before=LAST_SEEN_AT
    )

    assert list(deactivated) == []
