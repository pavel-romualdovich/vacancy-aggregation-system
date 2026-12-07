"""Contract: persisting a canonical vacancy."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.contract.repository.conftest import DEFAULT_KEY
from tests.support.builders import make_canonical_vacancy

if TYPE_CHECKING:
    from vacancy_aggregator.core.ports import VacancyRepository


async def test_creates_new_vacancy_as_given(repository: VacancyRepository) -> None:
    canonical = make_canonical_vacancy()
    await repository.save_canonical_vacancy(canonical)
    assert list(await repository.find_canonical_candidates(DEFAULT_KEY)) == [canonical]


async def test_updates_existing_vacancy_by_id(repository: VacancyRepository) -> None:
    canonical = make_canonical_vacancy()
    await repository.save_canonical_vacancy(canonical)
    updated = make_canonical_vacancy(
        canonical_id=canonical.id, description="python backend"
    )
    await repository.save_canonical_vacancy(updated)
    assert list(await repository.find_canonical_candidates(DEFAULT_KEY)) == [updated]


async def test_saving_same_vacancy_twice_keeps_it_unchanged(
    repository: VacancyRepository,
) -> None:
    canonical = make_canonical_vacancy()
    await repository.save_canonical_vacancy(canonical)
    await repository.save_canonical_vacancy(canonical)
    assert list(await repository.find_canonical_candidates(DEFAULT_KEY)) == [canonical]
