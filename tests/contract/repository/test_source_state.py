"""Contract: storing and retrieving source state."""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from tests.support.builders import LAST_SEEN_AT, make_source_state

if TYPE_CHECKING:
    from vacancy_aggregator.core.ports import VacancyRepository


async def test_returns_none_for_unknown_source(
    repository: VacancyRepository,
) -> None:
    assert await repository.find_source_state("unknown") is None


async def test_returns_saved_state(repository: VacancyRepository) -> None:
    state = make_source_state()
    await repository.save_source_state(state)
    assert await repository.find_source_state(state.source_key) == state


async def test_updates_existing_state_by_source_key(
    repository: VacancyRepository,
) -> None:
    state = make_source_state()
    await repository.save_source_state(state)
    updated = make_source_state(
        last_successful_full_scan_at=LAST_SEEN_AT + timedelta(days=1)
    )
    await repository.save_source_state(updated)
    assert await repository.find_source_state(state.source_key) == updated


async def test_allows_missing_last_successful_full_scan(
    repository: VacancyRepository,
) -> None:
    state = make_source_state(last_successful_full_scan_at=None)
    await repository.save_source_state(state)
    assert await repository.find_source_state(state.source_key) == state


async def test_states_of_different_sources_are_independent(
    repository: VacancyRepository,
) -> None:
    hh = make_source_state(source_key="hh")
    habr = make_source_state(
        source_key="habr",
        last_successful_full_scan_at=LAST_SEEN_AT + timedelta(days=2),
    )
    await repository.save_source_state(hh)
    await repository.save_source_state(habr)
    assert await repository.find_source_state("hh") == hh
    assert await repository.find_source_state("habr") == habr
