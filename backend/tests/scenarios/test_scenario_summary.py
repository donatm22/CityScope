from dataclasses import FrozenInstanceError

import pytest

from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.scenario_summary import ScenarioSummary


def test_summary_is_frozen_and_keeps_its_values() -> None:
    summary = ScenarioSummary("Morning commute", ScenarioStatus.READY)

    assert summary.name == "Morning commute"
    assert summary.status is ScenarioStatus.READY
    with pytest.raises(FrozenInstanceError):
        summary.name = "Changed"  # type: ignore[misc]
