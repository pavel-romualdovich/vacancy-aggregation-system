"""Test repository stubs: in-memory fake and failing stub."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Collection, Sequence
    from datetime import datetime
    from uuid import UUID

    from vacancy_aggregator.core.models.canonical_vacancy import CanonicalVacancy
    from vacancy_aggregator.core.models.source_state import SourceState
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
        self._source_states: dict[str, SourceState] = {}

    async def find_source_vacancy(self, ref: SourceRef) -> SourceVacancy | None:
        """Return the stored source vacancy for a ref, or None."""
        return self._sources.get(ref)

    async def deactivate_source_vacancies(
        self, source_key: str, *, last_seen_before: datetime
    ) -> Sequence[SourceVacancy]:
        """Atomically deactivate matching source vacancies and return them."""
        deactivated: list[SourceVacancy] = []
        for ref, source in list(self._sources.items()):
            if (
                source.ref.source == source_key
                and source.is_active
                and source.last_seen_at < last_seen_before
            ):
                updated = replace(source, is_active=False)
                self._sources[ref] = updated
                deactivated.append(updated)
        return tuple(deactivated)

    async def delete_inactive_canonical_vacancies(
        self, *, inactive_since_before: datetime
    ) -> Sequence[CanonicalVacancy]:
        """Atomically delete matching canonical vacancies and their sources."""
        deleted: list[CanonicalVacancy] = []
        for canonical_id, canonical in list(self._canonicals.items()):
            if (
                canonical.inactive_since is not None
                and canonical.inactive_since < inactive_since_before
            ):
                deleted.append(canonical)
                del self._canonicals[canonical_id]
                for ref, source in list(self._sources.items()):
                    if source.canonical_id == canonical_id:
                        del self._sources[ref]
        return tuple(deleted)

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

    async def find_canonical_vacancy(
        self, canonical_id: UUID
    ) -> CanonicalVacancy | None:
        """Return the stored canonical vacancy for an id, or None."""
        return self._canonicals.get(canonical_id)

    async def find_sources_of(self, canonical_id: UUID) -> Sequence[SourceVacancy]:
        """Return every source vacancy linked to a canonical vacancy."""
        return tuple(
            source
            for source in self._sources.values()
            if source.canonical_id == canonical_id
        )

    async def find_source_state(self, source_key: str) -> SourceState | None:
        """Return the stored state of a source, or None."""
        return self._source_states.get(source_key)

    async def save_source_vacancy(self, source: SourceVacancy) -> None:
        """Persist a source vacancy, upserting by ref."""
        self._sources[source.ref] = source

    async def save_canonical_vacancy(self, canonical: CanonicalVacancy) -> None:
        """Persist a canonical vacancy, upserting by id."""
        self._canonicals[canonical.id] = canonical

    async def save_source_state(self, state: SourceState) -> None:
        """Persist source state, upserting by source_key."""
        self._source_states[state.source_key] = state


class SelectiveFailingRepositoryStub(InMemoryVacancyRepository):
    """In-memory repository that fails the first lookup of selected refs."""

    def __init__(self, failing_refs: Collection[SourceRef]) -> None:
        super().__init__()
        self._failing_refs = frozenset(failing_refs)
        self._already_failed: set[SourceRef] = set()

    async def find_source_vacancy(self, ref: SourceRef) -> SourceVacancy | None:
        """Reject the first lookup of a selected ref and delegate afterwards."""
        if ref in self._failing_refs and ref not in self._already_failed:
            self._already_failed.add(ref)
            msg = "selected source vacancy unavailable"
            raise RuntimeError(msg)
        return await super().find_source_vacancy(ref)


class FailingRepositoryStub:
    """A VacancyRepository stub that raises RuntimeError on every call.

    Useful for testing error resilience — components that should not crash
    when the repository is unavailable.
    """

    async def find_source_vacancy(self, ref: SourceRef) -> SourceVacancy | None:  # noqa: ARG002
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)

    async def deactivate_source_vacancies(
        self,
        source_key: str,  # noqa: ARG002
        *,
        last_seen_before: datetime,  # noqa: ARG002
    ) -> Sequence[SourceVacancy]:
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)

    async def delete_inactive_canonical_vacancies(
        self,
        *,
        inactive_since_before: datetime,  # noqa: ARG002
    ) -> Sequence[CanonicalVacancy]:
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

    async def find_canonical_vacancy(
        self,
        canonical_id: UUID,  # noqa: ARG002
    ) -> CanonicalVacancy | None:
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)

    async def find_sources_of(self, canonical_id: UUID) -> Sequence[SourceVacancy]:  # noqa: ARG002
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)

    async def find_source_state(self, source_key: str) -> SourceState | None:  # noqa: ARG002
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

    async def save_source_state(self, state: SourceState) -> None:  # noqa: ARG002
        """Reject with an error."""
        msg = "db unavailable"
        raise RuntimeError(msg)
