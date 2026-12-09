"""Tests for the canonical activity lifecycle in refresh_canonical_vacancy."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from tests.support import (
    InMemoryVacancyRepository,
    make_canonical_vacancy,
    make_source_vacancy,
)

from vacancy_aggregator.core.models import SourceRef
from vacancy_aggregator.core.services.resolver import refresh_canonical_vacancy

NOW = datetime(2026, 2, 1, 12, 0)
PREVIOUSLY_INACTIVE_AT = NOW - timedelta(days=5)


@pytest.mark.parametrize(
    ("source_activities", "stored_inactive_since", "expected_inactive_since"),
    [
        pytest.param((True,), None, None, id="one-active-canonical-active"),
        pytest.param((False,), None, NOW, id="one-inactive-canonical-active"),
        pytest.param((True, True), None, None, id="all-active-canonical-active"),
        pytest.param((False, False), None, NOW, id="all-inactive-canonical-active"),
        pytest.param((True, False), None, None, id="mixed-canonical-active"),
        pytest.param(
            (True,),
            PREVIOUSLY_INACTIVE_AT,
            None,
            id="one-active-canonical-inactive",
        ),
        pytest.param(
            (False,),
            PREVIOUSLY_INACTIVE_AT,
            PREVIOUSLY_INACTIVE_AT,
            id="one-inactive-canonical-inactive",
        ),
        pytest.param(
            (True, True),
            PREVIOUSLY_INACTIVE_AT,
            None,
            id="all-active-canonical-inactive",
        ),
        pytest.param(
            (False, False),
            PREVIOUSLY_INACTIVE_AT,
            PREVIOUSLY_INACTIVE_AT,
            id="all-inactive-canonical-inactive",
        ),
        pytest.param(
            (True, False),
            PREVIOUSLY_INACTIVE_AT,
            None,
            id="mixed-canonical-inactive",
        ),
    ],
)
async def test_refresh_derives_canonical_activity(
    source_activities: tuple[bool, ...],
    stored_inactive_since: datetime | None,
    expected_inactive_since: datetime | None,
) -> None:
    repo = InMemoryVacancyRepository()
    canonical = make_canonical_vacancy(inactive_since=stored_inactive_since)
    await repo.save_canonical_vacancy(canonical)
    for index, is_active in enumerate(source_activities):
        await repo.save_source_vacancy(
            make_source_vacancy(
                ref=SourceRef("hh", str(index)),
                is_active=is_active,
                canonical_id=canonical.id,
            )
        )

    await refresh_canonical_vacancy(canonical.id, repo, now=NOW)

    refreshed = await repo.find_canonical_vacancy(canonical.id)
    assert refreshed is not None
    assert refreshed.inactive_since == expected_inactive_since
    assert refreshed.is_active is (expected_inactive_since is None)
