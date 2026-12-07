"""Canonical builders for domain models, shared by every test layer."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from vacancy_aggregator.core.models import (
    CanonicalVacancy,
    Employer,
    Region,
    SourceRef,
    SourceState,
    SourceVacancy,
    SourceVacancySnapshot,
    Title,
    VacancyBusinessFields,
    uuid7,
)

if TYPE_CHECKING:
    from uuid import UUID

    from vacancy_aggregator.core.models import Salary, Skills

PUBLISHED_AT = datetime(2026, 1, 1, 12, 0)
LAST_SEEN_AT = PUBLISHED_AT + timedelta(days=1)
DEFAULT_TITLE = Title("python developer")
DEFAULT_EMPLOYER = Employer("acme")
DEFAULT_REGION = Region("moscow")
DEFAULT_REF = SourceRef(source="hh", source_id="1")


def make_source_vacancy(
    *,
    ref: SourceRef = DEFAULT_REF,
    title: Title = DEFAULT_TITLE,
    published_at: datetime = PUBLISHED_AT,
    last_seen_at: datetime = LAST_SEEN_AT,
    employer: Employer = DEFAULT_EMPLOYER,
    description: str | None = None,
    salary: Salary | None = None,
    region: Region | None = DEFAULT_REGION,
    skills: Skills | None = None,
    detected_updated_at: datetime | None = None,
    canonical_id: UUID | None = None,
    is_active: bool = True,
) -> SourceVacancy:
    """Build a SourceVacancy with convenient defaults."""
    return SourceVacancy(
        ref=ref,
        business_fields=VacancyBusinessFields(
            title=title,
            employer=employer,
            description=description,
            salary=salary,
            region=region,
            skills=skills if skills is not None else _empty_skills(),
        ),
        published_at=published_at,
        last_seen_at=last_seen_at,
        detected_updated_at=detected_updated_at,
        canonical_id=canonical_id,
        is_active=is_active,
    )


def make_source_vacancy_snapshot(
    *,
    ref: SourceRef = DEFAULT_REF,
    title: Title = DEFAULT_TITLE,
    published_at: datetime | None = PUBLISHED_AT,
    collected_at: datetime = LAST_SEEN_AT,
    employer: Employer = DEFAULT_EMPLOYER,
    description: str | None = None,
    salary: Salary | None = None,
    region: Region | None = DEFAULT_REGION,
    skills: Skills | None = None,
    is_active: bool | None = None,
) -> SourceVacancySnapshot:
    """Build a SourceVacancySnapshot with convenient defaults."""
    return SourceVacancySnapshot(
        ref=ref,
        business_fields=VacancyBusinessFields(
            title=title,
            employer=employer,
            description=description,
            salary=salary,
            region=region,
            skills=skills if skills is not None else _empty_skills(),
        ),
        published_at=published_at,
        collected_at=collected_at,
        is_active=is_active,
    )


def make_canonical_vacancy(
    *,
    canonical_id: UUID | None = None,
    title: Title = DEFAULT_TITLE,
    published_at: datetime = PUBLISHED_AT,
    employer: Employer = DEFAULT_EMPLOYER,
    description: str | None = None,
    salary: Salary | None = None,
    region: Region | None = DEFAULT_REGION,
    skills: Skills | None = None,
    inactive_since: datetime | None = None,
) -> CanonicalVacancy:
    """Build a CanonicalVacancy with convenient defaults."""
    return CanonicalVacancy(
        id=canonical_id if canonical_id is not None else uuid7(),
        business_fields=VacancyBusinessFields(
            title=title,
            employer=employer,
            description=description,
            salary=salary,
            region=region,
            skills=skills if skills is not None else _empty_skills(),
        ),
        published_at=published_at,
        inactive_since=inactive_since,
    )


def make_source_state(
    *,
    source_key: str = "hh",
    last_successful_full_scan_at: datetime | None = LAST_SEEN_AT,
) -> SourceState:
    """Build a SourceState with convenient defaults."""
    return SourceState(
        source_key=source_key,
        last_successful_full_scan_at=last_successful_full_scan_at,
    )


def _empty_skills() -> Skills:
    """Return an empty Skills set (import deferred to avoid a cycle)."""
    from vacancy_aggregator.core.models import Skills

    return Skills()
