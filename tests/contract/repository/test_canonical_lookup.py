"""Contract: retrieving a canonical vacancy by id."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.support.builders import make_canonical_vacancy

from vacancy_aggregator.core.models import uuid7

if TYPE_CHECKING:
    from vacancy_aggregator.core.ports import VacancyRepository


async def test_returns_none_for_unknown_id(repository: VacancyRepository) -> None:
    assert await repository.find_canonical_vacancy(uuid7()) is None


async def test_returns_the_stored_vacancy(repository: VacancyRepository) -> None:
    canonical = make_canonical_vacancy()
    await repository.save_canonical_vacancy(canonical)
    assert await repository.find_canonical_vacancy(canonical.id) == canonical


async def test_returns_latest_saved_state(repository: VacancyRepository) -> None:
    canonical = make_canonical_vacancy()
    await repository.save_canonical_vacancy(canonical)
    updated = make_canonical_vacancy(
        canonical_id=canonical.id,
        description="python backend",
    )
    await repository.save_canonical_vacancy(updated)
    assert await repository.find_canonical_vacancy(canonical.id) == updated
