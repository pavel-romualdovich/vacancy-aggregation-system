"""Storage port used by the vacancy services."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime
    from uuid import UUID

    from vacancy_aggregator.core.models.canonical_vacancy import CanonicalVacancy
    from vacancy_aggregator.core.models.source_state import SourceState
    from vacancy_aggregator.core.models.source_vacancy import SourceVacancy
    from vacancy_aggregator.core.models.values import CandidateKey, SourceRef


class VacancyRepository(Protocol):
    """Storage contract used by the vacancy services.

    The repository is deliberately dumb: it stores and retrieves records by
    key, and knows nothing about the deduplication rule. Searching for
    candidates happens via :class:`CandidateKey`, which the rule itself
    produces — the final verdict stays in :func:`is_duplicate`.
    """

    async def find_source_vacancy(self, ref: SourceRef) -> SourceVacancy | None:
        """Return the stored source vacancy for a ref, or None."""
        ...

    async def deactivate_source_vacancies(
        self, source_key: str, *, last_seen_before: datetime
    ) -> Sequence[SourceVacancy]:
        """Atomically deactivate active source vacancies of one source.

        Only vacancies of ``source_key`` with ``last_seen_at`` strictly
        earlier than ``last_seen_before`` are deactivated. The returned
        records are already deactivated, so a repeated call returns an empty
        sequence.
        """
        ...

    async def delete_inactive_canonical_vacancies(
        self, *, inactive_since_before: datetime
    ) -> Sequence[CanonicalVacancy]:
        """Atomically delete inactive canonical vacancies and their sources.

        Only canonical vacancies with ``inactive_since`` strictly earlier
        than ``inactive_since_before`` are deleted. Active vacancies have no
        ``inactive_since`` and never match. Every source vacancy linked to a
        deleted canonical vacancy is deleted with it. The returned records
        are already deleted, so a repeated call returns an empty sequence.
        """
        ...

    async def find_canonical_candidates(
        self, key: CandidateKey
    ) -> Sequence[CanonicalVacancy]:
        """Return all canonical vacancies matching a dedup lookup key.

        The result is a superset of the true duplicates: the caller still
        applies :func:`is_duplicate` to reach the verdict.
        """
        ...

    async def find_canonical_vacancy(
        self, canonical_id: UUID
    ) -> CanonicalVacancy | None:
        """Return the stored canonical vacancy for an id, or None."""
        ...

    async def find_sources_of(self, canonical_id: UUID) -> Sequence[SourceVacancy]:
        """Return every source vacancy linked to a canonical vacancy."""
        ...

    async def find_source_state(self, source_key: str) -> SourceState | None:
        """Return the stored state of a source, or None."""
        ...

    async def save_source_vacancy(self, source: SourceVacancy) -> None:
        """Persist a source vacancy, upserting by ref."""
        ...

    async def save_canonical_vacancy(self, canonical: CanonicalVacancy) -> None:
        """Persist a canonical vacancy, upserting by id."""
        ...

    async def save_source_state(self, state: SourceState) -> None:
        """Persist source state, upserting by ``source_key``."""
        ...
