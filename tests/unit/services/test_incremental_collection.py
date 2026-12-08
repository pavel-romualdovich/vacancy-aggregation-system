"""Tests for the incremental vacancy collection service."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from tests.support import (
    FailingRepositoryStub,
    IncrementalSourceStub,
    InMemoryVacancyRepository,
    SelectiveFailingRepositoryStub,
    make_source_state,
    make_source_vacancy,
    make_source_vacancy_snapshot,
)

from vacancy_aggregator.core.models import SourceRef
from vacancy_aggregator.core.services.collector import collect_incremental_vacancies

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from vacancy_aggregator.core.models import SourceVacancySnapshot
    from vacancy_aggregator.core.models.source_state import SourceState

SINCE = datetime(2026, 1, 2, 0, 0)
NOW = datetime(2026, 1, 2, 12, 0)
FIRST_REF = SourceRef(source="test_incremental", source_id="1")
SECOND_REF = SourceRef(source="test_incremental", source_id="2")


class FailingIncrementalSourceStub(IncrementalSourceStub):
    """Incremental source whose fetch fails at call time."""

    def fetch_incremental_snapshots(
        self, since: datetime
    ) -> AsyncIterator[SourceVacancySnapshot]:
        """Raise immediately instead of yielding snapshots."""
        del since
        msg = "intentional incremental failure"
        raise RuntimeError(msg)


class IntermittentIncrementalSourceStub(IncrementalSourceStub):
    """Incremental source that yields one snapshot and then fails."""

    def fetch_incremental_snapshots(
        self, since: datetime
    ) -> AsyncIterator[SourceVacancySnapshot]:
        """Yield the stored snapshots and then raise."""
        del since

        async def _generate() -> AsyncIterator[SourceVacancySnapshot]:
            for snapshot in self._snapshots:
                yield snapshot
            msg = "incremental iteration failure"
            raise RuntimeError(msg)

        return _generate()


class StateSavingRepository(InMemoryVacancyRepository):
    """In-memory repository that records state save calls."""

    def __init__(self) -> None:
        super().__init__()
        self.saved_states: list[SourceState] = []

    async def save_source_state(self, state: SourceState) -> None:
        """Record the call and delegate to the in-memory storage."""
        self.saved_states.append(state)
        await super().save_source_state(state)


async def test_since_is_passed_to_the_source_unchanged() -> None:
    repo = InMemoryVacancyRepository()
    source = IncrementalSourceStub([])

    await collect_incremental_vacancies(source, repo, SINCE)

    assert source.since == SINCE


async def test_all_snapshots_are_stored() -> None:
    repo = InMemoryVacancyRepository()
    snapshots = [
        make_source_vacancy_snapshot(ref=FIRST_REF),
        make_source_vacancy_snapshot(ref=SECOND_REF),
    ]

    await collect_incremental_vacancies(IncrementalSourceStub(snapshots), repo, SINCE)

    for snapshot in snapshots:
        assert await repo.find_source_vacancy(snapshot.ref) is not None


async def test_empty_source_completes_without_changes() -> None:
    repo = InMemoryVacancyRepository()
    await collect_incremental_vacancies(IncrementalSourceStub([]), repo, SINCE)
    assert await repo.find_source_state("test_incremental") is None


async def test_source_state_is_not_modified_or_saved() -> None:
    repo = StateSavingRepository()
    old_state = make_source_state(
        source_key="test_incremental",
        last_successful_full_scan_at=NOW - timedelta(days=1),
    )
    await repo.save_source_state(old_state)
    repo.saved_states.clear()

    await collect_incremental_vacancies(IncrementalSourceStub([]), repo, SINCE)

    assert await repo.find_source_state("test_incremental") == old_state
    assert repo.saved_states == []


async def test_missing_vacancies_are_not_deactivated() -> None:
    repo = InMemoryVacancyRepository()
    existing = make_source_vacancy(ref=FIRST_REF)
    await repo.save_source_vacancy(existing)
    returned = make_source_vacancy_snapshot(ref=SECOND_REF)

    await collect_incremental_vacancies(IncrementalSourceStub([returned]), repo, SINCE)

    stored_existing = await repo.find_source_vacancy(FIRST_REF)
    assert stored_existing is not None
    assert stored_existing.is_active is True
    assert await repo.find_source_vacancy(SECOND_REF) is not None


async def test_fetch_error_propagates() -> None:
    with pytest.raises(RuntimeError, match="intentional incremental failure"):
        await collect_incremental_vacancies(
            FailingIncrementalSourceStub([]),
            InMemoryVacancyRepository(),
            SINCE,
        )


async def test_iterator_error_propagates_and_keeps_partial_results() -> None:
    repo = InMemoryVacancyRepository()
    snapshot = make_source_vacancy_snapshot(ref=FIRST_REF)

    with pytest.raises(RuntimeError, match="incremental iteration failure"):
        await collect_incremental_vacancies(
            IntermittentIncrementalSourceStub([snapshot]), repo, SINCE
        )

    assert await repo.find_source_vacancy(FIRST_REF) is not None


async def test_resolver_error_does_not_stop_remaining_snapshots() -> None:
    repo = SelectiveFailingRepositoryStub({FIRST_REF})
    source = IncrementalSourceStub(
        [
            make_source_vacancy_snapshot(ref=FIRST_REF),
            make_source_vacancy_snapshot(ref=SECOND_REF),
        ]
    )

    with pytest.raises(RuntimeError, match="selected source vacancy unavailable"):
        await collect_incremental_vacancies(source, repo, SINCE)

    assert await repo.find_source_vacancy(FIRST_REF) is None
    assert await repo.find_source_vacancy(SECOND_REF) is not None
    assert await repo.find_source_state("test_incremental") is None


async def test_resolver_error_propagates() -> None:
    with pytest.raises(RuntimeError, match="db unavailable"):
        await collect_incremental_vacancies(
            IncrementalSourceStub([make_source_vacancy_snapshot(ref=FIRST_REF)]),
            FailingRepositoryStub(),
            SINCE,
        )
