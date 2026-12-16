"""Point-in-time scenario data supplied to the simulation module."""

from __future__ import annotations

from dataclasses import dataclass

from .restriction import DirectionClosure, Restriction, SpeedReduction
from .traffic_flow import TrafficFlow


@dataclass(frozen=True)
class ScenarioSnapshot:
    """An immutable copy of a READY scenario for simulation."""

    scenario_id: int
    name: str
    duration_s: int
    seed: int
    traffic_flows: tuple[TrafficFlow, ...]
    restrictions: tuple[SpeedReduction | Restriction | DirectionClosure, ...]
