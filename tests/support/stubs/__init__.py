"""Test stubs: sources, repositories, and base classes."""

from tests.support.stubs.base import BaseVacancySourceStub
from tests.support.stubs.repositories import (
    FailingRepositoryStub,
    InMemoryVacancyRepository,
    SelectiveFailingRepositoryStub,
)
from tests.support.stubs.sources import (
    BaseExceptionSourceStub,
    CancelledErrorSourceStub,
    CountingSourceStub,
    FailingFetchStub,
    FirstSourceStub,
    IncrementalSourceStub,
    IntermittentSourceStub,
    SecondSourceStub,
)

__all__ = [
    "BaseExceptionSourceStub",
    "BaseVacancySourceStub",
    "CancelledErrorSourceStub",
    "CountingSourceStub",
    "FailingFetchStub",
    "FailingRepositoryStub",
    "FirstSourceStub",
    "InMemoryVacancyRepository",
    "IncrementalSourceStub",
    "IntermittentSourceStub",
    "SecondSourceStub",
    "SelectiveFailingRepositoryStub",
]
