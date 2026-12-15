from cityscope.business.scenarios import ScenarioSnapshot, ScenarioSummary
from cityscope.business.scenarios.scenario_status import ScenarioStatus


class FakeScenarioProvider:
    """ScenarioProvider that serves scenarios added by the test."""

    def __init__(self) -> None:
        self._scenarios: dict[int, tuple[ScenarioSnapshot, ScenarioStatus]] = {}

    def add_scenario(
        self,
        snapshot: ScenarioSnapshot,
        status: ScenarioStatus = ScenarioStatus.READY,
    ) -> None:
        self._scenarios[snapshot.scenario_id] = (snapshot, status)

    def get_snapshot(self, scenario_id: int) -> ScenarioSnapshot:
        snapshot, status = self._find(scenario_id)
        if status is not ScenarioStatus.READY:
            raise ValueError(f"Scenario {scenario_id} is not READY")
        return snapshot

    def get_summary(self, scenario_id: int) -> ScenarioSummary:
        snapshot, status = self._find(scenario_id)
        return ScenarioSummary(snapshot.name, status)

    def _find(self, scenario_id: int) -> tuple[ScenarioSnapshot, ScenarioStatus]:
        if scenario_id not in self._scenarios:
            raise ValueError(f"Unknown scenario: {scenario_id}")
        return self._scenarios[scenario_id]
