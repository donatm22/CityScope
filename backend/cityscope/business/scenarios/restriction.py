"""Immutable restriction data used by scenario snapshots."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Restriction:
    """A time-bounded restriction affecting one road-network segment."""

    segment_id: str
    start_s: int
    end_s: int
    reason: str

    def is_active_at(self, time_s: int) -> bool:
        return self.start_s <= time_s < self.end_s


@dataclass(frozen=True)
class DirectionClosure(Restriction):
    exempt_classes: tuple[str, ...] = ()


@dataclass(frozen=True)
class SpeedReduction(Restriction):
    new_speed_limit_kmh: float
