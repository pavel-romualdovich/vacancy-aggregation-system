"""SourceState — collection lifecycle state of a single source."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from datetime import datetime


@dataclass(frozen=True, kw_only=True)
class SourceState:
    """Stored lifecycle state of a vacancy source.

    ``last_successful_full_scan_at`` is the moment the source was last fully
    and successfully collected. It is ``None`` until the first successful
    full collection and is updated only after a complete successful run.
    """

    source_key: str
    last_successful_full_scan_at: datetime | None = None
