from dataclasses import replace

import pytest

from cityscope.business.scenarios import (
    ScenarioProvider,
    ScenarioSnapshot,
    ScenarioSummary,
)
from cityscope.business.scenarios.scenario_status import ScenarioStatus


class FakeScenarioProvider(ScenarioProvider):
    """Small in-test provider that enforces the public contract."""

    def __init__(self) -> None:
        self._statuses = {
            1: ScenarioStatus.DRAFT,
            2: ScenarioStatus.READY,
            3: ScenarioStatus.ARCHIVED,
        }
        self._names = {
            1: "Draft scenario",
            2: "Ready scenario",
            3: "Archived scenario",
        }
        self._snapshots = {
            2: ScenarioSnapshot(
                scenario_id=2,
                name="Ready scenario",
                duration_s=900,
                seed=7,
                traffic_flows=(),
                restrictions=(),
            )
        }

    def get_snapshot(self, scenario_id: int) -> ScenarioSnapshot:
        if self._statuses.get(scenario_id) is not ScenarioStatus.READY:
            raise ValueError("scenario must exist and be READY")

        return replace(self._snapshots[scenario_id])

    def get_summary(self, scenario_id: int) -> ScenarioSummary:
        try:
            return ScenarioSummary(self._names[scenario_id], self._statuses[scenario_id])
        except KeyError as error:
            raise ValueError("scenario must exist") from error


def test_get_snapshot_rejects_draft_scenario() -> None:
    with pytest.raises(ValueError):
        FakeScenarioProvider().get_snapshot(1)


def test_get_snapshot_rejects_unknown_scenario() -> None:
    with pytest.raises(ValueError):
        FakeScenarioProvider().get_snapshot(999)


def test_get_summary_rejects_unknown_scenario() -> None:
    with pytest.raises(ValueError):
        FakeScenarioProvider().get_summary(999)


@pytest.mark.parametrize(
    ("scenario_id", "status"),
    [
        (1, ScenarioStatus.DRAFT),
        (2, ScenarioStatus.READY),
        (3, ScenarioStatus.ARCHIVED),
    ],
)
def test_get_summary_returns_each_scenario_status(
    scenario_id: int, status: ScenarioStatus
) -> None:
    summary = FakeScenarioProvider().get_summary(scenario_id)

    assert summary.status is status
