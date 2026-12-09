"""Tests for missing-vacancy and TTL deactivation services."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import pytest
from tests.support import (
    InMemoryVacancyRepository,
    make_source_state,
    make_source_vacancy,
)

from vacancy_aggregator.core.models import SourceRef
from vacancy_aggregator.core.services.deactivator import (
    deactivate_expired_source_vacancies,
    deactivate_missing_source_vacancies,
)
from vacancy_aggregator.core.services.merger import build_canonical_vacancy

if TYPE_CHECKING:
    from vacancy_aggregator.core.models import CanonicalVacancy, SourceVacancy

BASE = datetime(2026, 1, 1, 12, 0)
SCAN_AT = BASE + timedelta(days=1)
NOW = BASE + timedelta(days=3)
TTL = timedelta(days=2)
HH_STALE_REF = SourceRef("hh", "stale")
HH_FRESH_REF = SourceRef("hh", "fresh")
HABR_STALE_REF = SourceRef("habr", "stale")


async def link(
    repo: InMemoryVacancyRepository,
    source: SourceVacancy,
) -> tuple[SourceVacancy, CanonicalVacancy]:
    """Persist a source vacancy together with its canonical vacancy."""
    canonical = build_canonical_vacancy([source])
    await repo.save_canonical_vacancy(canonical)
    linked = replace(source, canonical_id=canonical.id)
    await repo.save_source_vacancy(linked)
    return linked, canonical


class CountingCanonicalSaveRepository(InMemoryVacancyRepository):
    """In-memory repository that counts canonical vacancy saves."""

    def __init__(self) -> None:
        super().__init__()
        self.canonical_save_count = 0

    async def save_canonical_vacancy(self, canonical: CanonicalVacancy) -> None:
        """Count the save and delegate to the in-memory storage."""
        self.canonical_save_count += 1
        await super().save_canonical_vacancy(canonical)


async def test_missing_without_source_state_does_nothing() -> None:
    repo = InMemoryVacancyRepository()
    source, canonical = await link(
        repo, make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    )

    await deactivate_missing_source_vacancies("hh", repo, NOW)

    assert await repo.find_source_vacancy(source.ref) == source
    assert await repo.find_canonical_vacancy(canonical.id) == canonical


async def test_missing_without_successful_full_scan_does_nothing() -> None:
    repo = InMemoryVacancyRepository()
    source, canonical = await link(
        repo, make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    )
    await repo.save_source_state(
        make_source_state(source_key="hh", last_successful_full_scan_at=None)
    )

    await deactivate_missing_source_vacancies("hh", repo, NOW)

    assert await repo.find_source_vacancy(source.ref) == source
    assert await repo.find_canonical_vacancy(canonical.id) == canonical


@pytest.mark.parametrize(
    ("is_active", "last_seen_at", "expected_is_active"),
    [
        pytest.param(
            True,
            SCAN_AT - timedelta(days=1),
            False,
            id="active-seen-before-scan",
        ),
        pytest.param(True, SCAN_AT, True, id="active-seen-at-scan"),
        pytest.param(
            True,
            SCAN_AT + timedelta(days=1),
            True,
            id="active-seen-after-scan",
        ),
        pytest.param(
            False,
            SCAN_AT - timedelta(days=1),
            False,
            id="inactive-seen-before-scan",
        ),
        pytest.param(False, SCAN_AT, False, id="inactive-seen-at-scan"),
        pytest.param(
            False,
            SCAN_AT + timedelta(days=1),
            False,
            id="inactive-seen-after-scan",
        ),
    ],
)
async def test_missing_deactivates_only_active_vacancies_seen_before_scan(
    is_active: bool,
    last_seen_at: datetime,
    expected_is_active: bool,
) -> None:
    repo = InMemoryVacancyRepository()
    source, canonical = await link(
        repo,
        make_source_vacancy(
            ref=HH_STALE_REF,
            last_seen_at=last_seen_at,
            is_active=is_active,
        ),
    )
    state = make_source_state(
        source_key="hh",
        last_successful_full_scan_at=SCAN_AT,
    )
    await repo.save_source_state(state)

    await deactivate_missing_source_vacancies("hh", repo, NOW)

    stored_source = await repo.find_source_vacancy(source.ref)
    assert stored_source is not None
    assert stored_source.is_active is expected_is_active
    stored_canonical = await repo.find_canonical_vacancy(canonical.id)
    if is_active and last_seen_at < SCAN_AT:
        assert stored_canonical == replace(canonical, inactive_since=NOW)
    else:
        assert stored_canonical == canonical
    assert await repo.find_source_state("hh") == state


async def test_missing_deactivates_only_stale_vacancies_of_the_source() -> None:
    repo = InMemoryVacancyRepository()
    stale, stale_canonical = await link(
        repo, make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    )
    fresh, fresh_canonical = await link(
        repo, make_source_vacancy(ref=HH_FRESH_REF, last_seen_at=SCAN_AT)
    )
    other_source, other_canonical = await link(
        repo, make_source_vacancy(ref=HABR_STALE_REF, last_seen_at=BASE)
    )
    state = make_source_state(source_key="hh", last_successful_full_scan_at=SCAN_AT)
    await repo.save_source_state(state)

    await deactivate_missing_source_vacancies("hh", repo, NOW)

    deactivated = await repo.find_source_vacancy(stale.ref)
    assert deactivated is not None
    assert deactivated.is_active is False
    assert (await repo.find_source_vacancy(fresh.ref)) == fresh
    assert (await repo.find_source_vacancy(other_source.ref)) == other_source
    assert await repo.find_canonical_vacancy(stale_canonical.id) == replace(
        stale_canonical, inactive_since=NOW
    )
    assert await repo.find_canonical_vacancy(fresh_canonical.id) == fresh_canonical
    assert await repo.find_canonical_vacancy(other_canonical.id) == other_canonical
    assert await repo.find_source_state("hh") == state


async def test_missing_refreshes_each_canonical_once() -> None:
    repo = CountingCanonicalSaveRepository()
    first = make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    second = make_source_vacancy(
        ref=SourceRef("hh", "stale-2"),
        last_seen_at=BASE,
    )
    canonical = build_canonical_vacancy([first, second])
    await repo.save_canonical_vacancy(canonical)
    await repo.save_source_vacancy(replace(first, canonical_id=canonical.id))
    await repo.save_source_vacancy(replace(second, canonical_id=canonical.id))
    await repo.save_source_state(
        make_source_state(source_key="hh", last_successful_full_scan_at=SCAN_AT)
    )
    repo.canonical_save_count = 0

    await deactivate_missing_source_vacancies("hh", repo, NOW)

    assert repo.canonical_save_count == 1


async def test_missing_keeps_canonical_active_while_another_source_is_active() -> None:
    repo = InMemoryVacancyRepository()
    hh, canonical = await link(
        repo, make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    )
    habr, _ = await link(
        repo, make_source_vacancy(ref=HABR_STALE_REF, last_seen_at=NOW)
    )
    # Re-link both source records to the same canonical vacancy.
    await repo.save_source_vacancy(replace(hh, canonical_id=canonical.id))
    await repo.save_source_vacancy(replace(habr, canonical_id=canonical.id))
    await repo.save_source_state(
        make_source_state(source_key="hh", last_successful_full_scan_at=SCAN_AT)
    )

    await deactivate_missing_source_vacancies("hh", repo, NOW)

    stored_hh = await repo.find_source_vacancy(hh.ref)
    stored_habr = await repo.find_source_vacancy(habr.ref)
    assert stored_hh is not None
    assert stored_hh.is_active is False
    assert stored_habr is not None
    assert stored_habr.is_active is True
    stored_canonical = await repo.find_canonical_vacancy(canonical.id)
    assert stored_canonical is not None
    assert stored_canonical.is_active is True


async def test_missing_deactivates_canonical_when_all_sources_are_inactive() -> None:
    repo = InMemoryVacancyRepository()
    hh = make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    habr = make_source_vacancy(ref=HABR_STALE_REF, last_seen_at=BASE)
    canonical = build_canonical_vacancy([hh])
    await repo.save_canonical_vacancy(canonical)
    await repo.save_source_vacancy(replace(hh, canonical_id=canonical.id))
    await repo.save_source_vacancy(replace(habr, canonical_id=canonical.id))
    await repo.save_source_state(
        make_source_state(source_key="hh", last_successful_full_scan_at=SCAN_AT)
    )
    await repo.save_source_state(
        make_source_state(source_key="habr", last_successful_full_scan_at=SCAN_AT)
    )

    await deactivate_missing_source_vacancies("hh", repo, NOW)
    still_active = await repo.find_canonical_vacancy(canonical.id)
    assert still_active is not None
    assert still_active.is_active is True

    await deactivate_missing_source_vacancies("habr", repo, NOW + timedelta(days=1))

    inactive = await repo.find_canonical_vacancy(canonical.id)
    assert inactive is not None
    assert inactive.is_active is False
    assert inactive.inactive_since == NOW + timedelta(days=1)


async def test_missing_is_idempotent() -> None:
    repo = InMemoryVacancyRepository()
    source, canonical = await link(
        repo, make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    )
    await repo.save_source_state(
        make_source_state(source_key="hh", last_successful_full_scan_at=SCAN_AT)
    )

    await deactivate_missing_source_vacancies("hh", repo, NOW)
    first = await repo.find_canonical_vacancy(canonical.id)
    await deactivate_missing_source_vacancies("hh", repo, NOW + timedelta(days=5))

    stored = await repo.find_source_vacancy(source.ref)
    assert stored is not None
    assert stored.is_active is False
    second = await repo.find_canonical_vacancy(canonical.id)
    assert second == first
    assert second is not None
    assert second.inactive_since == NOW


@pytest.mark.parametrize(
    ("is_active", "last_seen_at", "expected_is_active"),
    [
        pytest.param(
            True,
            NOW - TTL - timedelta(days=1),
            False,
            id="active-seen-before-expiration",
        ),
        pytest.param(True, NOW - TTL, True, id="active-seen-at-expiration"),
        pytest.param(
            True,
            NOW - TTL + timedelta(days=1),
            True,
            id="active-seen-after-expiration",
        ),
        pytest.param(
            False,
            NOW - TTL - timedelta(days=1),
            False,
            id="inactive-seen-before-expiration",
        ),
        pytest.param(False, NOW - TTL, False, id="inactive-seen-at-expiration"),
        pytest.param(
            False,
            NOW - TTL + timedelta(days=1),
            False,
            id="inactive-seen-after-expiration",
        ),
    ],
)
async def test_ttl_deactivates_only_active_vacancies_older_than_ttl(
    is_active: bool,
    last_seen_at: datetime,
    expected_is_active: bool,
) -> None:
    repo = InMemoryVacancyRepository()
    source, canonical = await link(
        repo,
        make_source_vacancy(
            ref=HH_STALE_REF,
            last_seen_at=last_seen_at,
            is_active=is_active,
        ),
    )

    await deactivate_expired_source_vacancies("hh", repo, NOW, TTL)

    stored_source = await repo.find_source_vacancy(source.ref)
    assert stored_source is not None
    assert stored_source.is_active is expected_is_active
    stored_canonical = await repo.find_canonical_vacancy(canonical.id)
    if is_active and last_seen_at < NOW - TTL:
        assert stored_canonical == replace(canonical, inactive_since=NOW)
    else:
        assert stored_canonical == canonical


async def test_ttl_deactivates_only_expired_vacancies_of_the_source() -> None:
    repo = InMemoryVacancyRepository()
    expired, expired_canonical = await link(
        repo, make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    )
    at_boundary, boundary_canonical = await link(
        repo, make_source_vacancy(ref=HH_FRESH_REF, last_seen_at=SCAN_AT)
    )
    other_source, other_canonical = await link(
        repo, make_source_vacancy(ref=HABR_STALE_REF, last_seen_at=BASE)
    )
    state = make_source_state(source_key="hh", last_successful_full_scan_at=SCAN_AT)
    await repo.save_source_state(state)

    await deactivate_expired_source_vacancies("hh", repo, NOW, TTL)

    deactivated = await repo.find_source_vacancy(expired.ref)
    assert deactivated is not None
    assert deactivated.is_active is False
    assert await repo.find_source_vacancy(at_boundary.ref) == at_boundary
    assert await repo.find_source_vacancy(other_source.ref) == other_source
    assert await repo.find_canonical_vacancy(expired_canonical.id) == replace(
        expired_canonical, inactive_since=NOW
    )
    assert (
        await repo.find_canonical_vacancy(boundary_canonical.id) == boundary_canonical
    )
    assert await repo.find_canonical_vacancy(other_canonical.id) == other_canonical
    assert await repo.find_source_state("hh") == state


async def test_ttl_is_idempotent() -> None:
    repo = InMemoryVacancyRepository()
    source, canonical = await link(
        repo, make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    )

    await deactivate_expired_source_vacancies("hh", repo, NOW, TTL)
    first = await repo.find_canonical_vacancy(canonical.id)
    await deactivate_expired_source_vacancies("hh", repo, NOW + timedelta(days=5), TTL)

    stored = await repo.find_source_vacancy(source.ref)
    assert stored is not None
    assert stored.is_active is False
    second = await repo.find_canonical_vacancy(canonical.id)
    assert second == first
    assert second is not None
    assert second.inactive_since == NOW


async def test_ttl_leaves_unlinked_vacancy_without_error() -> None:
    repo = InMemoryVacancyRepository()
    source = make_source_vacancy(ref=HH_STALE_REF, last_seen_at=BASE)
    await repo.save_source_vacancy(source)

    await deactivate_expired_source_vacancies("hh", repo, NOW, TTL)

    stored = await repo.find_source_vacancy(source.ref)
    assert stored is not None
    assert stored.is_active is False
