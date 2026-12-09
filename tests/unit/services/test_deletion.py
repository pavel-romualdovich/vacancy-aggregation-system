"""Tests for the expired canonical vacancy deletion service."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from tests.support import (
    InMemoryVacancyRepository,
    make_canonical_vacancy,
    make_source_vacancy,
)

from vacancy_aggregator.core.models import SourceRef
from vacancy_aggregator.core.services.deletion import (
    delete_expired_canonical_vacancies,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from vacancy_aggregator.core.models import CanonicalVacancy, SourceVacancy

NOW = datetime(2026, 2, 1, 12, 0)
RETENTION = timedelta(days=30)
CUTOFF = NOW - RETENTION


async def save_linked(
    repo: InMemoryVacancyRepository,
    canonical: CanonicalVacancy,
    sources: Sequence[SourceVacancy],
) -> None:
    """Persist a canonical vacancy and source vacancies linked to it."""
    await repo.save_canonical_vacancy(canonical)
    for source in sources:
        await repo.save_source_vacancy(
            make_source_vacancy(
                ref=source.ref,
                canonical_id=canonical.id,
                is_active=source.is_active,
            )
        )


@pytest.mark.parametrize(
    ("inactive_since", "expected_deleted"),
    [
        pytest.param(None, False, id="active"),
        pytest.param(CUTOFF - timedelta(days=1), True, id="inactive-before-cutoff"),
        pytest.param(CUTOFF, False, id="inactive-at-cutoff"),
        pytest.param(CUTOFF + timedelta(days=1), False, id="inactive-after-cutoff"),
    ],
)
async def test_deletes_only_inactive_vacancies_older_than_retention(
    inactive_since: datetime | None,
    expected_deleted: bool,
) -> None:
    repo = InMemoryVacancyRepository()
    canonical = make_canonical_vacancy(inactive_since=inactive_since)
    source = make_source_vacancy()
    await save_linked(repo, canonical, [source])

    await delete_expired_canonical_vacancies(repo, NOW, RETENTION)

    stored_canonical = await repo.find_canonical_vacancy(canonical.id)
    stored_source = await repo.find_source_vacancy(source.ref)
    if expected_deleted:
        assert stored_canonical is None
        assert stored_source is None
    else:
        assert stored_canonical == canonical
        assert stored_source is not None


async def test_deletes_all_sources_linked_to_an_expired_canonical() -> None:
    repo = InMemoryVacancyRepository()
    expired = make_canonical_vacancy(inactive_since=CUTOFF - timedelta(days=1))
    kept = make_canonical_vacancy()
    expired_sources = [
        make_source_vacancy(),
        make_source_vacancy(ref=SourceRef("habr", "1")),
    ]
    kept_source = make_source_vacancy(ref=SourceRef("hh", "kept"))
    await save_linked(repo, expired, expired_sources)
    await save_linked(repo, kept, [kept_source])

    await delete_expired_canonical_vacancies(repo, NOW, RETENTION)

    assert await repo.find_canonical_vacancy(expired.id) is None
    assert list(await repo.find_sources_of(expired.id)) == []
    for source in expired_sources:
        assert await repo.find_source_vacancy(source.ref) is None
    assert await repo.find_canonical_vacancy(kept.id) == kept
    assert await repo.find_source_vacancy(kept_source.ref) is not None


async def test_keeps_active_canonical_even_with_inactive_source() -> None:
    repo = InMemoryVacancyRepository()
    canonical = make_canonical_vacancy()
    source = make_source_vacancy(is_active=False)
    await save_linked(repo, canonical, [source])

    await delete_expired_canonical_vacancies(repo, NOW, RETENTION)

    assert await repo.find_canonical_vacancy(canonical.id) == canonical
    assert await repo.find_source_vacancy(source.ref) is not None


async def test_is_idempotent() -> None:
    repo = InMemoryVacancyRepository()
    canonical = make_canonical_vacancy(inactive_since=CUTOFF - timedelta(days=1))
    await repo.save_canonical_vacancy(canonical)

    await delete_expired_canonical_vacancies(repo, NOW, RETENTION)
    await delete_expired_canonical_vacancies(repo, NOW + timedelta(days=1), RETENTION)

    assert await repo.find_canonical_vacancy(canonical.id) is None


async def test_retention_is_taken_from_parameter() -> None:
    repo = InMemoryVacancyRepository()
    canonical = make_canonical_vacancy(inactive_since=CUTOFF)
    await repo.save_canonical_vacancy(canonical)

    await delete_expired_canonical_vacancies(repo, NOW, RETENTION - timedelta(days=1))

    assert await repo.find_canonical_vacancy(canonical.id) is None
