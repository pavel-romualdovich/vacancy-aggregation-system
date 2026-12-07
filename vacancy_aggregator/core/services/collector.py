"""Domain service: collecting vacancy data from multiple sources.

The collector drives the :class:`FullVacancySource` →
:func:`resolve_vacancy_snapshot` pipeline: it iterates over every configured
source and forwards each snapshot to the resolver. A failure in any source or
snapshot never stops the remaining sources from being processed.
"""

from __future__ import annotations

from contextlib import suppress
from typing import TYPE_CHECKING

from vacancy_aggregator.core.services.deduplicator import DEFAULT_WINDOW
from vacancy_aggregator.core.services.resolver import resolve_vacancy_snapshot

if TYPE_CHECKING:
    from collections.abc import Iterable
    from datetime import timedelta

    from vacancy_aggregator.core.ports.repository import VacancyRepository
    from vacancy_aggregator.core.ports.vacancy_source import FullVacancySource


async def collect_all(
    repo: VacancyRepository,
    sources: Iterable[FullVacancySource],
    *,
    window: timedelta = DEFAULT_WINDOW,
) -> None:
    """Collect and resolve every snapshot from every source.

    Each source is processed sequentially. A failure in one source
    (fetch or snapshot resolution) is caught and never blocks the
    remaining sources.

    Args:
        repo: The repository used by the resolver to persist vacancies.
        sources: Vacancy sources to collect from.
        window: Deduplication time window passed to the resolver.
    """
    for source in sources:
        try:
            snapshots = source.fetch_all_snapshots()
        except Exception:  # noqa: S112 — intentionally swallowed
            continue

        try:
            async for snapshot in snapshots:
                with suppress(Exception):
                    await resolve_vacancy_snapshot(snapshot, repo, window=window)
        except Exception:  # noqa: S110 — intentionally swallowed
            pass
