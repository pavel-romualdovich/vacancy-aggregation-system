"""Contract: searching active source vacancies by last seen date."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from tests.support.builders import LAST_SEEN_AT, make_source_vacancy

from vacancy_aggregator.core.models import SourceRef

if TYPE_CHECKING:
    from vacancy_aggregator.core.ports import VacancyRepository


async def test_returns_only_active_vacancies_of_the_source_seen_before(
    repository: VacancyRepository,
) -> None:
    bound = LAST_SEEN_AT
    expected = make_source_vacancy(
        ref=SourceRef("hh", "stale"),
        last_seen_at=bound - timedelta(days=1),
    )
    await repository.save_source_vacancy(expected)
    await repository.save_source_vacancy(
        make_source_vacancy(ref=SourceRef("hh", "inactive"), is_active=False)
    )
    await repository.save_source_vacancy(
        make_source_vacancy(ref=SourceRef("hh", "at-bound"), last_seen_at=bound)
    )
    await repository.save_source_vacancy(
        make_source_vacancy(
            ref=SourceRef("hh", "after-bound"),
            last_seen_at=bound + timedelta(days=1),
        )
    )
    await repository.save_source_vacancy(
        make_source_vacancy(ref=SourceRef("habr", "other-source"))
    )

    found = list(
        await repository.find_active_source_vacancies("hh", last_seen_before=bound)
    )

    assert found == [expected]


async def test_returns_empty_when_nothing_matches(
    repository: VacancyRepository,
) -> None:
    await repository.save_source_vacancy(
        make_source_vacancy(ref=SourceRef("hh", "fresh"), last_seen_at=LAST_SEEN_AT)
    )
    assert (
        list(
            await repository.find_active_source_vacancies(
                "hh", last_seen_before=LAST_SEEN_AT
            )
        )
        == []
    )
