from dataclasses import FrozenInstanceError

import pytest

from cityscope.business.scenarios.restriction import Restriction
from cityscope.business.scenarios.scenario_snapshot import ScenarioSnapshot
from cityscope.business.scenarios.traffic_flow import TrafficFlow


def test_snapshot_is_frozen() -> None:
    snapshot = ScenarioSnapshot(
        scenario_id=1,
        name="Morning commute",
        duration_s=900,
        seed=42,
        traffic_flows=(
            TrafficFlow("origin", "destination", 300, 0, 900),
        ),
        restrictions=(Restriction("segment", 60, 540, "road work"),),
    )

    with pytest.raises(FrozenInstanceError):
        snapshot.name = "Changed"  # type: ignore[misc]
