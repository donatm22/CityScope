"""Immutable traffic-flow data used by scenario snapshots."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TrafficFlow:
    """Traffic demand between two road-network edges during an interval."""

    origin_edge_id: str
    destination_edge_id: str
    vehicles_per_hour: int
    begin_s: int
    end_s: int
    vehicle_class: str = "CAR"
