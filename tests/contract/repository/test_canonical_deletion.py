"""Contract: atomic deletion of expired canonical vacancies."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from tests.support import make_canonical_vacancy, make_source_vacancy
from tests.support.builders import LAST_SEEN_AT

from vacancy_aggregator.core.models import SourceRef

if TYPE_CHECKING:
    from vacancy_aggregator.core.ports import VacancyRepository


async def test_deletes_only_inactive_vacancies_older_than_bound(
    repository: VacancyRepository,
) -> None:
    bound = LAST_SEEN_AT
    active = make_canonical_vacancy()
    older = make_canonical_vacancy(inactive_since=bound - timedelta(days=1))
    at_bound = make_canonical_vacancy(inactive_since=bound)
    newer = make_canonical_vacancy(inactive_since=bound + timedelta(days=1))
    for canonical in (active, older, at_bound, newer):
        await repository.save_canonical_vacancy(canonical)

    deleted = list(
        await repository.delete_inactive_canonical_vacancies(
            inactive_since_before=bound
        )
    )

    assert deleted == [older]
    assert await repository.find_canonical_vacancy(active.id) == active
    assert await repository.find_canonical_vacancy(older.id) is None
    assert await repository.find_canonical_vacancy(at_bound.id) == at_bound
    assert await repository.find_canonical_vacancy(newer.id) == newer


async def test_deletes_source_vacancies_linked_to_deleted_canonical(
    repository: VacancyRepository,
) -> None:
    bound = LAST_SEEN_AT
    deleted_canonical = make_canonical_vacancy(inactive_since=bound - timedelta(days=1))
    kept_canonical = make_canonical_vacancy()
    deleted_sources = (
        make_source_vacancy(canonical_id=deleted_canonical.id),
        make_source_vacancy(
            ref=SourceRef("habr", "linked"),
            canonical_id=deleted_canonical.id,
        ),
    )
    kept_source = make_source_vacancy(
        ref=SourceRef("hh", "kept"),
        canonical_id=kept_canonical.id,
    )
    unlinked_source = make_source_vacancy(ref=SourceRef("hh", "unlinked"))
    await repository.save_canonical_vacancy(deleted_canonical)
    await repository.save_canonical_vacancy(kept_canonical)
    for source in (*deleted_sources, kept_source, unlinked_source):
        await repository.save_source_vacancy(source)

    await repository.delete_inactive_canonical_vacancies(inactive_since_before=bound)

    assert await repository.find_canonical_vacancy(deleted_canonical.id) is None
    assert list(await repository.find_sources_of(deleted_canonical.id)) == []
    for source in deleted_sources:
        assert await repository.find_source_vacancy(source.ref) is None
    assert await repository.find_source_vacancy(kept_source.ref) == kept_source
    assert await repository.find_source_vacancy(unlinked_source.ref) == unlinked_source


async def test_repeated_deletion_returns_nothing(
    repository: VacancyRepository,
) -> None:
    expired = make_canonical_vacancy(inactive_since=LAST_SEEN_AT - timedelta(days=1))
    await repository.save_canonical_vacancy(expired)

    first = list(
        await repository.delete_inactive_canonical_vacancies(
            inactive_since_before=LAST_SEEN_AT
        )
    )
    second = list(
        await repository.delete_inactive_canonical_vacancies(
            inactive_since_before=LAST_SEEN_AT
        )
    )

    assert first == [expired]
    assert second == []


async def test_returns_empty_when_nothing_matches(
    repository: VacancyRepository,
) -> None:
    active = make_canonical_vacancy()
    await repository.save_canonical_vacancy(active)

    deleted = await repository.delete_inactive_canonical_vacancies(
        inactive_since_before=LAST_SEEN_AT
    )

    assert list(deleted) == []
    assert await repository.find_canonical_vacancy(active.id) == active
