"""Small scenario metadata supplied to the analysis module."""

from dataclasses import dataclass

from .scenario_status import ScenarioStatus


@dataclass(frozen=True)
class ScenarioSummary:
    """The name and lifecycle status of a scenario."""

    name: str
    status: ScenarioStatus
