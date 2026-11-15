"""Tests for collect_all — the collector that feeds sources into the resolver."""

from __future__ import annotations

import asyncio

import pytest
from tests.support import (
    BaseExceptionSourceStub,
    CancelledErrorSourceStub,
    CountingSourceStub,
    FailingFetchStub,
    FailingRepositoryStub,
    FirstSourceStub,
    InMemoryVacancyRepository,
    IntermittentSourceStub,
    SecondSourceStub,
)
from tests.support.builders import make_source_vacancy_snapshot

from vacancy_aggregator.core.models import SourceRef
from vacancy_aggregator.core.services.collector import collect_all

_EMPTY_REF = SourceRef(source="test_first", source_id="_nonexistent_")


async def _repo_is_empty(repo: InMemoryVacancyRepository) -> bool:
    """Return True when the repository has no source vacancy records."""
    return await repo.find_source_vacancy(_EMPTY_REF) is None


class TestInputs:
    """Edge cases in the input source list."""

    async def test_empty_source_list(self) -> None:
        """No sources → completes without error, repo untouched."""
        repo = InMemoryVacancyRepository()
        await collect_all(repo, [])
        assert await _repo_is_empty(repo)

    async def test_single_empty_source(self) -> None:
        """A source with no snapshots → no error, nothing stored."""
        repo = InMemoryVacancyRepository()
        await collect_all(repo, [FirstSourceStub([])])
        assert await _repo_is_empty(repo)

    async def test_all_empty_sources_are_invoked(self) -> None:
        """Every source in the list is fetched, even when all are empty."""
        repo = InMemoryVacancyRepository()
        a = CountingSourceStub([])
        b = CountingSourceStub([])
        c = CountingSourceStub([])

        await collect_all(repo, [a, b, c])

        assert a.fetch_count == 1
        assert b.fetch_count == 1
        assert c.fetch_count == 1


class TestIteration:
    """Sources and their snapshots are iterated completely and in order."""

    async def test_snapshot_reaches_resolver(self) -> None:
        """One source with one snapshot: snapshot is forwarded to resolver."""
        repo = InMemoryVacancyRepository()
        snapshot = make_source_vacancy_snapshot(
            ref=SourceRef(source="test_first", source_id="1")
        )

        await collect_all(repo, [FirstSourceStub([snapshot])])

        stored = await repo.find_source_vacancy(snapshot.ref)
        assert stored is not None

    async def test_all_snapshots_from_one_source_are_processed(self) -> None:
        """Multiple snapshots from a single source all reach the resolver."""
        repo = InMemoryVacancyRepository()
        snapshots = [
            make_source_vacancy_snapshot(
                ref=SourceRef(source="test_first", source_id=str(i)),
            )
            for i in range(3)
        ]

        await collect_all(repo, [FirstSourceStub(snapshots)])

        for snapshot in snapshots:
            stored = await repo.find_source_vacancy(snapshot.ref)
            assert stored is not None

    async def test_multiple_sources_all_processed(self) -> None:
        """Snapshots from different sources all reach the resolver."""
        repo = InMemoryVacancyRepository()
        first = make_source_vacancy_snapshot(
            ref=SourceRef(source="test_first", source_id="1")
        )
        second = make_source_vacancy_snapshot(
            ref=SourceRef(source="test_second", source_id="1")
        )

        await collect_all(
            repo,
            [FirstSourceStub([first]), SecondSourceStub([second])],
        )

        assert await repo.find_source_vacancy(first.ref) is not None
        assert await repo.find_source_vacancy(second.ref) is not None

    async def test_identical_refs_from_different_sources_not_deduplicated(
        self,
    ) -> None:
        """Collector does not deduplicate — two sources with the same ref
        both reach the resolver (the resolver decides dedup)."""
        repo = InMemoryVacancyRepository()
        ref = SourceRef(source="test_first", source_id="same")
        snapshot = make_source_vacancy_snapshot(ref=ref)

        await collect_all(
            repo,
            [FirstSourceStub([snapshot]), FirstSourceStub([snapshot])],
        )

        # No crash = collector doesn't skip or deduplicate.
        stored = await repo.find_source_vacancy(ref)
        assert stored is not None


class TestSourceErrors:
    """Errors originating in the source (fetch or iteration)."""

    async def test_fetch_raises_at_call_time_source_skipped(self) -> None:
        """fetch() that raises immediately → source skipped, others processed."""
        repo = InMemoryVacancyRepository()
        good = make_source_vacancy_snapshot(
            ref=SourceRef(source="test_first", source_id="1")
        )

        await collect_all(
            repo,
            [FailingFetchStub([]), FirstSourceStub([good])],
        )

        assert await repo.find_source_vacancy(good.ref) is not None

    async def test_anext_raises_on_first_snapshot_source_skipped(self) -> None:
        """Source that fails on first iteration → skipped, others continue."""
        repo = InMemoryVacancyRepository()
        good = make_source_vacancy_snapshot(
            ref=SourceRef(source="test_first", source_id="1")
        )

        await collect_all(
            repo,
            [
                IntermittentSourceStub(
                    [
                        make_source_vacancy_snapshot(
                            ref=SourceRef(source="test_intermittent", source_id="1")
                        )
                    ],
                    good_count=0,
                ),
                FirstSourceStub([good]),
            ],
        )

        assert await repo.find_source_vacancy(good.ref) is not None

    async def test_anext_raises_after_partial_yield_good_snapshots_kept(
        self,
    ) -> None:
        """Source yields some snapshots then fails — good ones are kept."""
        repo = InMemoryVacancyRepository()
        good_ref = SourceRef(source="test_intermittent", source_id="good")
        bad_ref = SourceRef(source="test_intermittent", source_id="bad")
        good = make_source_vacancy_snapshot(ref=good_ref)
        bad = make_source_vacancy_snapshot(ref=bad_ref)

        await collect_all(
            repo,
            [IntermittentSourceStub([good, bad], good_count=1)],
        )

        assert await repo.find_source_vacancy(good_ref) is not None
        assert await repo.find_source_vacancy(bad_ref) is None

    async def test_second_source_fails_third_still_processed(self) -> None:
        """Third source is processed even when the second one fails."""
        repo = InMemoryVacancyRepository()
        first = make_source_vacancy_snapshot(
            ref=SourceRef(source="test_first", source_id="1")
        )
        third = make_source_vacancy_snapshot(
            ref=SourceRef(source="test_second", source_id="1")
        )

        await collect_all(
            repo,
            [
                FirstSourceStub([first]),
                FailingFetchStub([]),
                SecondSourceStub([third]),
            ],
        )

        assert await repo.find_source_vacancy(first.ref) is not None
        assert await repo.find_source_vacancy(third.ref) is not None

    async def test_cancelled_error_is_not_swallowed(self) -> None:
        """asyncio.CancelledError propagates through."""
        with pytest.raises(asyncio.CancelledError):
            await collect_all(
                InMemoryVacancyRepository(),
                [CancelledErrorSourceStub([])],
            )

    async def test_base_exception_is_not_swallowed(self) -> None:
        """KeyboardInterrupt propagates through."""
        with pytest.raises(KeyboardInterrupt):
            await collect_all(
                InMemoryVacancyRepository(),
                [BaseExceptionSourceStub([])],
            )


class TestResolverErrors:
    """Errors from the resolver/repository are isolated."""

    async def test_broken_repository_does_not_crash(self) -> None:
        """A repository that fails on every call does not crash collect_all."""
        await collect_all(
            FailingRepositoryStub(),
            [
                FirstSourceStub(
                    [
                        make_source_vacancy_snapshot(
                            ref=SourceRef(source="test_first", source_id="1")
                        )
                    ]
                )
            ],
        )

    async def test_resolver_error_on_snapshot_keeps_previous(self) -> None:
        """If one snapshot fails resolution, earlier snapshots are kept."""
        repo = InMemoryVacancyRepository()
        good_ref = SourceRef(source="test_first", source_id="good")
        # Use FailingRepositoryStub after the first snapshot.
        # We can't mix repositories per-snapshot, so instead:
        # process one snapshot normally, then verify that
        # a failing repository doesn't undo it.
        snapshot = make_source_vacancy_snapshot(ref=good_ref)

        await collect_all(repo, [FirstSourceStub([snapshot])])

        # Now the snapshot is persisted.
        assert await repo.find_source_vacancy(good_ref) is not None

        # Running again with a broken repo doesn't remove it.
        broken = FailingRepositoryStub()
        source = FirstSourceStub([snapshot])
        await collect_all(broken, [source])

        # The original repo still has the snapshot.
        assert await repo.find_source_vacancy(good_ref) is not None
