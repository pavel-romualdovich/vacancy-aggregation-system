"""Ports: contracts between the domain core and the outside world."""

from vacancy_aggregator.core.ports.repository import VacancyRepository
from vacancy_aggregator.core.ports.vacancy_source import (
    FullVacancySource,
    IncrementalVacancySource,
    VacancySource,
)

__all__ = [
    "FullVacancySource",
    "IncrementalVacancySource",
    "VacancyRepository",
    "VacancySource",
]
