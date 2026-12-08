"""Shared test doubles and builders."""

from tests.support.builders import (
    make_canonical_vacancy,
    make_source_state,
    make_source_vacancy,
    make_source_vacancy_snapshot,
)
from tests.support.stubs import (
    BaseExceptionSourceStub,
    BaseVacancySourceStub,
    CancelledErrorSourceStub,
    CountingSourceStub,
    FailingFetchStub,
    FailingRepositoryStub,
    FirstSourceStub,
    IncrementalSourceStub,
    InMemoryVacancyRepository,
    IntermittentSourceStub,
    SecondSourceStub,
    SelectiveFailingRepositoryStub,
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
    "make_canonical_vacancy",
    "make_source_state",
    "make_source_vacancy",
    "make_source_vacancy_snapshot",
]
