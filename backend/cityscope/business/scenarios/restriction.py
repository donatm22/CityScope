"""Immutable restriction data used by scenario snapshots."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Restriction:
    """A time-bounded restriction affecting one road-network segment."""

    segment_id: str
    start_s: int
    end_s: int
    reason: str
