"""Tests for the full vacancy collection service."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from tests.support import (
    BaseExceptionSourceStub,
    CancelledErrorSourceStub,
    FailingFetchStub,
    FailingRepositoryStub,
    FirstSourceStub,
    InMemoryVacancyRepository,
    IntermittentSourceStub,
    SelectiveFailingRepositoryStub,
    make_source_state,
    make_source_vacancy_snapshot,
)

from vacancy_aggregator.core.models import FullCollectionStatus, SourceRef
from vacancy_aggregator.core.services.collector import collect_all_vacancies

if TYPE_CHECKING:
    from vacancy_aggregator.core.models.source_state import SourceState

NOW = datetime(2026, 1, 2, 12, 0)
FIRST_REF = SourceRef(source="test_first", source_id="1")
SECOND_REF = SourceRef(source="test_first", source_id="2")


class StateSaveFailingRepository(InMemoryVacancyRepository):
    """In-memory repository whose source state saving can be disabled."""

    def __init__(self) -> None:
        super().__init__()
        self.fail_saves = False

    async def save_source_state(self, state: SourceState) -> None:
        """Reject with an error when failure is enabled."""
        if self.fail_saves:
            msg = "state storage unavailable"
            raise RuntimeError(msg)
        await super().save_source_state(state)


class StateRecordingRepository(InMemoryVacancyRepository):
    """In-memory repository that records source state save calls."""

    def __init__(self) -> None:
        super().__init__()
        self.saved_states: list[SourceState] = []

    async def save_source_state(self, state: SourceState) -> None:
        """Record the call and delegate to the in-memory storage."""
        self.saved_states.append(state)
        await super().save_source_state(state)


async def test_empty_source_is_a_successful_full_collection() -> None:
    repo = InMemoryVacancyRepository()

    result = await collect_all_vacancies(FirstSourceStub([]), repo, NOW)

    assert result is FullCollectionStatus.SUCCEEDED
    assert await repo.find_source_state("test_first") == make_source_state(
        source_key="test_first", last_successful_full_scan_at=NOW
    )


async def test_all_snapshots_are_stored() -> None:
    repo = InMemoryVacancyRepository()
    snapshots = [
        make_source_vacancy_snapshot(ref=FIRST_REF),
        make_source_vacancy_snapshot(ref=SECOND_REF),
    ]

    result = await collect_all_vacancies(FirstSourceStub(snapshots), repo, NOW)

    assert result is FullCollectionStatus.SUCCEEDED
    for snapshot in snapshots:
        assert await repo.find_source_vacancy(snapshot.ref) is not None
    assert await repo.find_source_state("test_first") == make_source_state(
        source_key="test_first", last_successful_full_scan_at=NOW
    )


async def test_successful_collection_updates_previous_state() -> None:
    repo = InMemoryVacancyRepository()
    old_state = make_source_state(
        source_key="test_first", last_successful_full_scan_at=NOW - timedelta(days=1)
    )
    await repo.save_source_state(old_state)

    await collect_all_vacancies(FirstSourceStub([]), repo, NOW)

    assert await repo.find_source_state("test_first") == make_source_state(
        source_key="test_first", last_successful_full_scan_at=NOW
    )


async def test_snapshot_error_fails_without_saving_state() -> None:
    repo = StateRecordingRepository()
    ref = SourceRef(source="test_intermittent", source_id="1")
    failed_ref = SourceRef(source="test_intermittent", source_id="2")
    source = IntermittentSourceStub(
        [
            make_source_vacancy_snapshot(ref=ref),
            make_source_vacancy_snapshot(ref=failed_ref),
        ],
        good_count=1,
    )

    result = await collect_all_vacancies(source, repo, NOW)

    assert result is FullCollectionStatus.FAILED
    assert repo.saved_states == []


async def test_fetch_error_fails_without_updating_state() -> None:
    repo = InMemoryVacancyRepository()
    old_state = make_source_state(
        source_key="test_first", last_successful_full_scan_at=NOW - timedelta(days=1)
    )
    await repo.save_source_state(old_state)

    result = await collect_all_vacancies(FailingFetchStub([]), repo, NOW)

    assert result is FullCollectionStatus.FAILED
    assert await repo.find_source_state("test_first") == old_state


async def test_iterator_error_fails_and_keeps_partial_results() -> None:
    repo = InMemoryVacancyRepository()
    old_state = make_source_state(
        source_key="test_intermittent",
        last_successful_full_scan_at=NOW - timedelta(days=1),
    )
    await repo.save_source_state(old_state)
    ref = SourceRef(source="test_intermittent", source_id="1")
    failed_ref = SourceRef(source="test_intermittent", source_id="2")
    snapshot = make_source_vacancy_snapshot(ref=ref)
    failed_snapshot = make_source_vacancy_snapshot(ref=failed_ref)
    source = IntermittentSourceStub([snapshot, failed_snapshot], good_count=1)

    result = await collect_all_vacancies(source, repo, NOW)

    assert result is FullCollectionStatus.FAILED
    assert await repo.find_source_vacancy(ref) is not None
    assert await repo.find_source_vacancy(failed_ref) is None
    assert await repo.find_source_state("test_intermittent") == old_state


async def test_repository_error_fails_collection() -> None:
    result = await collect_all_vacancies(
        FirstSourceStub([make_source_vacancy_snapshot(ref=FIRST_REF)]),
        FailingRepositoryStub(),
        NOW,
    )

    assert result is FullCollectionStatus.FAILED


async def test_resolver_error_does_not_stop_remaining_snapshots() -> None:
    repo = SelectiveFailingRepositoryStub({FIRST_REF})
    old_state = make_source_state(
        source_key="test_first",
        last_successful_full_scan_at=NOW - timedelta(days=1),
    )
    await repo.save_source_state(old_state)
    source = FirstSourceStub(
        [
            make_source_vacancy_snapshot(ref=FIRST_REF),
            make_source_vacancy_snapshot(ref=SECOND_REF),
        ]
    )

    result = await collect_all_vacancies(source, repo, NOW)

    assert result is FullCollectionStatus.FAILED
    assert await repo.find_source_vacancy(FIRST_REF) is None
    assert await repo.find_source_vacancy(SECOND_REF) is not None
    assert await repo.find_source_state("test_first") == old_state


async def test_state_save_error_fails_collection() -> None:
    repo = StateSaveFailingRepository()
    repo.fail_saves = True

    result = await collect_all_vacancies(FirstSourceStub([]), repo, NOW)

    assert result is FullCollectionStatus.FAILED


async def test_state_save_error_keeps_previous_state() -> None:
    repo = StateSaveFailingRepository()
    old_state = make_source_state(
        source_key="test_first",
        last_successful_full_scan_at=NOW - timedelta(days=1),
    )
    await repo.save_source_state(old_state)
    repo.fail_saves = True

    result = await collect_all_vacancies(FirstSourceStub([]), repo, NOW)

    assert result is FullCollectionStatus.FAILED
    assert await repo.find_source_state("test_first") == old_state


async def test_cancelled_error_is_not_swallowed() -> None:
    with pytest.raises(asyncio.CancelledError):
        await collect_all_vacancies(
            CancelledErrorSourceStub([]), InMemoryVacancyRepository(), NOW
        )


async def test_base_exception_is_not_swallowed() -> None:
    with pytest.raises(KeyboardInterrupt):
        await collect_all_vacancies(
            BaseExceptionSourceStub([]), InMemoryVacancyRepository(), NOW
        )
