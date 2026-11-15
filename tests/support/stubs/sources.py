"""Concrete test vacancy source stubs."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from tests.support.stubs.base import BaseVacancySourceStub

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from vacancy_aggregator.core.models.source_vacancy_snapshot import (
        SourceVacancySnapshot,
    )


class FirstSourceStub(BaseVacancySourceStub):
    """First test vacancy source stub."""

    source_key = "test_first"


class SecondSourceStub(BaseVacancySourceStub):
    """Second test vacancy source stub."""

    source_key = "test_second"


class FailingFetchStub(BaseVacancySourceStub):
    """A source stub whose fetch() fails at call time."""

    source_key = "test_failing"

    def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Raise immediately instead of yielding snapshots."""
        msg = "intentional test failure"
        raise RuntimeError(msg)


class CountingSourceStub(BaseVacancySourceStub):
    """A source stub that counts how many times fetch() was invoked.

    Useful for verifying that every source in a list is called.
    """

    source_key = "test_counting"

    def __init__(self, snapshots: list[SourceVacancySnapshot] | None = None) -> None:
        if snapshots is None:
            snapshots = []
        super().__init__(snapshots)
        self.fetch_count = 0

    def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Increment counter and delegate to parent."""
        self.fetch_count += 1
        return super().fetch()


class IntermittentSourceStub(BaseVacancySourceStub):
    """A source stub that yields a fixed number of snapshots, then fails.

    ``good_count`` snapshots are yielded successfully; the next iteration
    raises the given ``error``.
    """

    source_key = "test_intermittent"

    def __init__(
        self,
        snapshots: list[SourceVacancySnapshot],
        *,
        good_count: int,
        error: Exception | None = None,
    ) -> None:
        super().__init__(snapshots)
        self._good_count = good_count
        self._error = (
            error if error is not None else RuntimeError("intermittent failure")
        )
        self._iterations = 0

    def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Yield up to good_count snapshots, then raise."""

        async def _generate() -> AsyncIterator[SourceVacancySnapshot]:
            for i, snapshot in enumerate(self._snapshots):
                if i >= self._good_count:
                    raise self._error
                yield snapshot

        return _generate()


class CancelledErrorSourceStub(BaseVacancySourceStub):
    """A source stub that raises asyncio.CancelledError on first iteration."""

    source_key = "test_cancelled"

    def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Raise CancelledError."""

        async def _generate() -> AsyncIterator[SourceVacancySnapshot]:
            raise asyncio.CancelledError()
            yield  # pragma: no cover

        return _generate()


class BaseExceptionSourceStub(BaseVacancySourceStub):
    """A source stub that raises KeyboardInterrupt on first iteration."""

    source_key = "test_base_exception"

    def fetch(self) -> AsyncIterator[SourceVacancySnapshot]:
        """Raise KeyboardInterrupt."""

        async def _generate() -> AsyncIterator[SourceVacancySnapshot]:
            raise KeyboardInterrupt()
            yield  # pragma: no cover

        return _generate()
