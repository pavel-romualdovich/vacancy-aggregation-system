"""Shared test doubles and builders."""

from tests.support.builders import (
    make_canonical_vacancy,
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
    InMemoryVacancyRepository,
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
    "IntermittentSourceStub",
    "SecondSourceStub",
    "make_canonical_vacancy",
    "make_source_vacancy",
    "make_source_vacancy_snapshot",
]
