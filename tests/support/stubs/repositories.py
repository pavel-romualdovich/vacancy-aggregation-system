"""Test repository stubs: in-memory fake and failing stub."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence
    from uuid import UUID

    from vacancy_aggregator.core.models.canonical_vacancy import CanonicalVacancy
    from vacancy_aggregator.core.models.source_vacancy import SourceVacancy
    from vacancy_aggregator.core.models.values import CandidateKey, SourceRef


class InMemoryVacancyRepository:
    """A trivial VacancyRepository backed by dicts.

    Records are stored by key and returned as tuples. Sufficient for unit
    tests of the resolver and for contract tests of other implementations.
    """

    def __init__(self) -> None:
        """Create an empty repository."""
        self._sources: dict[SourceRef, SourceVacancy] = {}
        self._canonicals: dict[UUID, CanonicalVacancy] = {}

    async def find_source_vacancy(self, ref: SourceRef) -> SourceVacancy | None:
        """Return the stored source vacancy for a ref, or None."""
        return self._sources.get(ref)

    async def find_canonical_candidates(
        self, key: CandidateKey
    ) -> Sequence[CanonicalVacancy]:
        """Return all canonical vacancies matching a dedup lookup key."""
        return tuple(
            canonical
            for canonical in self._canonicals.values()
            if (
                canonical.business_fields.employer,
                canonical.business_fields.title,
                canonical.business_fields.region,
            )
            == (key.employer, key.title, key.region)
        )

    async def find_sources_of(self, canonical_id: UUID) -> Sequence[SourceVacancy]:
        """Return every source vacancy linked to a canonical vacancy."""
        return tuple(
            source
            for source in self._sources.values()
            if source.canonical_id == canonical_id
        )

    async def save_source_vacancy(self, source: SourceVacancy) -> None:
        """Persist a source vacancy, upserting by ref."""
        self._sources[source.ref] = source

    async def save_canonical_vacancy(self, canonical: CanonicalVacancy) -> None:
        """Persist a canonical vacancy, upserting by id."""
        self._canonicals[canonical.id] = canonical


class FailingRepositoryStub:
    """A VacancyRepository stub that raises RuntimeError on every call.

    Useful for testing error resilience — components that should not crash
    when the repository is unavailable.
    """

    async def find_source_vacancy(self, ref: SourceRef) -> SourceVacancy | None:  # noqa: ARG002
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)

    async def find_canonical_candidates(
        self,
        key: CandidateKey,  # noqa: ARG002
    ) -> Sequence[CanonicalVacancy]:
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)

    async def find_sources_of(self, canonical_id: UUID) -> Sequence[SourceVacancy]:  # noqa: ARG002
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)

    async def save_source_vacancy(self, source: SourceVacancy) -> None:  # noqa: ARG002
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)

    async def save_canonical_vacancy(self, canonical: CanonicalVacancy) -> None:  # noqa: ARG002
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)
