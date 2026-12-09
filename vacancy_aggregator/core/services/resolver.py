"""Domain service: linking source vacancy snapshots to canonical vacancies."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from vacancy_aggregator.core.models.source_vacancy import SourceVacancy
from vacancy_aggregator.core.services.deduplicator import (
    DEFAULT_WINDOW,
    candidate_key,
    is_duplicate,
)
from vacancy_aggregator.core.services.merger import build_canonical_vacancy

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime, timedelta
    from uuid import UUID

    from vacancy_aggregator.core.models.canonical_vacancy import CanonicalVacancy
    from vacancy_aggregator.core.models.source_vacancy_snapshot import (
        SourceVacancySnapshot,
    )
    from vacancy_aggregator.core.ports.repository import VacancyRepository


async def resolve_vacancy_snapshot(
    snapshot: SourceVacancySnapshot,
    repo: VacancyRepository,
    *,
    window: timedelta = DEFAULT_WINDOW,
) -> None:
    """Reconcile a single snapshot with the stored aggregate state.

    A snapshot whose source reference was never seen before materializes
    the first source vacancy record and links it to a canonical vacancy. A
    record without a canonical link is updated and the linking is retried:
    with exactly one duplicate the record is attached and the canonical
    refreshed, with several it stays unlinked until the ambiguity
    resolves. A linked record is updated in place and its canonical vacancy
    is refreshed only when the business fields or the activity changed.
    """
    stored_source_vacancy = await repo.find_source_vacancy(snapshot.ref)

    if stored_source_vacancy is None:
        created_source_vacancy = SourceVacancy.from_snapshot(snapshot)
        await _resolve_source_vacancy_linking(
            created_source_vacancy, repo, window=window
        )
        return

    built_updated_source_vacancy = _build_updated_source_vacancy(
        stored_source_vacancy, snapshot
    )

    if stored_source_vacancy.canonical_id is None:
        await _resolve_source_vacancy_linking(
            built_updated_source_vacancy, repo, window=window
        )
    else:
        await repo.save_source_vacancy(built_updated_source_vacancy)
        if _snapshot_changes_source_vacancy(stored_source_vacancy, snapshot):
            await refresh_canonical_vacancy(
                stored_source_vacancy.canonical_id,
                repo,
                now=snapshot.collected_at,
            )


def _build_updated_source_vacancy(
    stored_source_vacancy: SourceVacancy,
    snapshot: SourceVacancySnapshot,
) -> SourceVacancy:
    """Return the stored source vacancy updated with a new snapshot.

    ``published_at`` is never refreshed by later snapshots;
    ``detected_updated_at`` records the moment the business fields or the
    activity changed.
    """
    new_is_active = (
        snapshot.is_active
        if snapshot.is_active is not None
        else stored_source_vacancy.is_active
    )
    new_detected_updated_at = (
        snapshot.collected_at
        if _snapshot_changes_source_vacancy(stored_source_vacancy, snapshot)
        else stored_source_vacancy.detected_updated_at
    )
    return replace(
        stored_source_vacancy,
        business_fields=snapshot.business_fields,
        last_seen_at=snapshot.collected_at,
        detected_updated_at=new_detected_updated_at,
        is_active=new_is_active,
    )


def _snapshot_changes_source_vacancy(
    stored_source_vacancy: SourceVacancy,
    snapshot: SourceVacancySnapshot,
) -> bool:
    """Return True when the snapshot differs from the stored source vacancy."""
    if stored_source_vacancy.business_fields != snapshot.business_fields:
        return True
    return (
        snapshot.is_active is not None
        and snapshot.is_active != stored_source_vacancy.is_active
    )


async def _resolve_source_vacancy_linking(
    source_vacancy: SourceVacancy,
    repo: VacancyRepository,
    *,
    window: timedelta,
) -> None:
    """Store the source vacancy record and link it to a canonical vacancy.

    With no duplicates a fresh canonical vacancy is created and linked; with
    exactly one the record is linked to it and the canonical refreshed; with
    several the record is stored without a link until a later snapshot
    resolves the ambiguity.
    """
    canonical_duplicates = await _find_canonical_duplicates(
        source_vacancy, repo, window=window
    )
    match canonical_duplicates:
        case []:
            built_canonical_vacancy = build_canonical_vacancy([source_vacancy])
            if not source_vacancy.is_active:
                built_canonical_vacancy = replace(
                    built_canonical_vacancy,
                    inactive_since=source_vacancy.last_seen_at,
                )
            await repo.save_canonical_vacancy(built_canonical_vacancy)
            await repo.save_source_vacancy(
                replace(source_vacancy, canonical_id=built_canonical_vacancy.id)
            )
        case [existing_canonical_vacancy]:
            await repo.save_source_vacancy(
                replace(source_vacancy, canonical_id=existing_canonical_vacancy.id)
            )
            await refresh_canonical_vacancy(
                existing_canonical_vacancy.id,
                repo,
                now=source_vacancy.last_seen_at,
            )
        case _:
            await repo.save_source_vacancy(source_vacancy)


async def _find_canonical_duplicates(
    source_vacancy: SourceVacancy,
    repo: VacancyRepository,
    *,
    window: timedelta,
) -> list[CanonicalVacancy]:
    """Return the stored canonical vacancies duplicating the given source record.

    Candidates are looked up by the deduplication key; a record without a
    region cannot be a duplicate and yields no candidates.
    """
    built_candidate_key = candidate_key(source_vacancy)
    if built_candidate_key is None:
        return []
    candidate_canonical_vacancies = await repo.find_canonical_candidates(
        built_candidate_key
    )
    return [
        existing_canonical_vacancy
        for existing_canonical_vacancy in candidate_canonical_vacancies
        if is_duplicate(source_vacancy, existing_canonical_vacancy, window=window)
    ]


async def refresh_canonical_vacancy(
    canonical_vacancy_id: UUID,
    repo: VacancyRepository,
    *,
    now: datetime,
) -> None:
    """Refresh a stored canonical vacancy from its linked source records.

    The lifecycle follows the linked source records: the canonical vacancy is
    active while at least one source vacancy is active. When all of them are
    inactive, ``inactive_since`` keeps the existing value on a repeated
    refresh or is set to ``now`` on the transition.
    """
    linked_source_vacancies = await repo.find_sources_of(canonical_vacancy_id)
    if not linked_source_vacancies:
        msg = f"canonical vacancy {canonical_vacancy_id} has no linked sources"
        raise LookupError(msg)
    stored_canonical_vacancy = await repo.find_canonical_vacancy(canonical_vacancy_id)
    if stored_canonical_vacancy is None:
        msg = f"canonical vacancy {canonical_vacancy_id} is not found"
        raise LookupError(msg)
    built_canonical_vacancy = build_canonical_vacancy(linked_source_vacancies)
    await repo.save_canonical_vacancy(
        replace(
            built_canonical_vacancy,
            id=canonical_vacancy_id,
            inactive_since=_derive_inactive_since(
                stored_canonical_vacancy,
                linked_source_vacancies,
                now=now,
            ),
        )
    )


def _derive_inactive_since(
    stored_canonical_vacancy: CanonicalVacancy,
    linked_source_vacancies: Sequence[SourceVacancy],
    *,
    now: datetime,
) -> datetime | None:
    """Return the lifecycle marker for the refreshed canonical vacancy."""
    if any(source.is_active for source in linked_source_vacancies):
        return None
    if stored_canonical_vacancy.inactive_since is not None:
        return stored_canonical_vacancy.inactive_since
    return now
