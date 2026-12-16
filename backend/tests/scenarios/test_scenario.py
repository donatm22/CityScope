from collections.abc import Callable

import pytest

from cityscope.business.scenarios.restriction import DirectionClosure
from cityscope.business.scenarios.scenario import Scenario
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.traffic_flow import TrafficFlow

FLOW = TrafficFlow("a", "b", 300, 0, 900)
CLOSURE = DirectionClosure("c", 60, 540, "road work")

EDITS: list[Callable[[Scenario], None]] = [
    lambda scenario: scenario.change_details("Other", 600, 1),
    lambda scenario: scenario.add_flow(FLOW),
    lambda scenario: scenario.remove_flow(0),
    lambda scenario: scenario.add_restriction(CLOSURE),
    lambda scenario: scenario.remove_restriction(0),
]


def make_scenario(status: ScenarioStatus) -> Scenario:
    return Scenario("Morning", 900, 42, [FLOW], [CLOSURE], status, id=1, version=1)


def test_new_scenario_is_an_empty_draft() -> None:
    scenario = Scenario("Morning")

    assert scenario.status is ScenarioStatus.DRAFT
    assert (scenario.id, scenario.duration_s) == (None, 900)
    assert (scenario.traffic_flows, scenario.restrictions) == ((), ())


@pytest.mark.parametrize("edit", EDITS)
def test_every_edit_returns_the_scenario_to_draft(
    edit: Callable[[Scenario], None],
) -> None:
    scenario = make_scenario(ScenarioStatus.READY)
    edit(scenario)

    assert scenario.status is ScenarioStatus.DRAFT


@pytest.mark.parametrize("edit", [*EDITS, Scenario.mark_ready, Scenario.archive])
def test_archived_scenario_cannot_change(edit: Callable[[Scenario], None]) -> None:
    scenario = make_scenario(ScenarioStatus.ARCHIVED)

    with pytest.raises(ValueError, match="ARCHIVED"):
        edit(scenario)
    assert scenario.name == "Morning"
    assert scenario.traffic_flows == (FLOW,)
    assert scenario.restrictions == (CLOSURE,)


@pytest.mark.parametrize("index", [-1, 1])
def test_removing_an_unknown_item_changes_nothing(index: int) -> None:
    scenario = make_scenario(ScenarioStatus.READY)

    with pytest.raises(ValueError):
        scenario.remove_flow(index)
    with pytest.raises(ValueError):
        scenario.remove_restriction(index)
    assert scenario.status is ScenarioStatus.READY


def test_snapshot_does_not_change_with_the_scenario() -> None:
    scenario = make_scenario(ScenarioStatus.READY)
    snapshot = scenario.to_snapshot()
    scenario.remove_flow(0)
    scenario.change_details("Other", 600, 1)

    assert (snapshot.scenario_id, snapshot.name) == (1, "Morning")
    assert (snapshot.duration_s, snapshot.seed) == (900, 42)
    assert snapshot.traffic_flows == (FLOW,)
    assert snapshot.restrictions == (CLOSURE,)


@pytest.mark.parametrize("status", [ScenarioStatus.DRAFT, ScenarioStatus.ARCHIVED])
def test_only_a_ready_scenario_has_a_snapshot(status: ScenarioStatus) -> None:
    with pytest.raises(ValueError, match="not READY"):
        make_scenario(status).to_snapshot()
