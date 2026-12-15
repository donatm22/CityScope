"""Interface consumed by the simulation and analysis modules."""

from __future__ import annotations

from typing import Protocol

from .scenario_snapshot import ScenarioSnapshot
from .scenario_summary import ScenarioSummary


class ScenarioProvider(Protocol):
    """Structural interface, chosen so consumers depend on behavior, not inheritance.

    Implementations raise ``ValueError`` when an operation's documented
    precondition is not satisfied.
    """

    def get_snapshot(self, scenario_id: int) -> ScenarioSnapshot:
        """Return an immutable copy of an existing READY scenario.

        Raises:
            ValueError: If the scenario is unknown or is not READY.
        """

        ...

    def get_summary(self, scenario_id: int) -> ScenarioSummary:
        """Return the name and status of an existing scenario.

        Raises:
            ValueError: If the scenario is unknown.
        """

        ...
