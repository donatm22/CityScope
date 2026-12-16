import pytest

from cityscope.business.scenarios.restriction import DirectionClosure, SpeedReduction
from cityscope.business.scenarios.scenario import Scenario
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.data.scenarios import ScenarioRepository

FLOWS = (TrafficFlow("a", "d", 300, 0, 900), TrafficFlow("a", "b", 10, 60, 90, "BUS"))
RESTRICTIONS = (
    DirectionClosure("b", 60, 540, "Mbyllja e rrugës", ("BUS", "TRUCK")),
    SpeedReduction("c", 0, 900, "school", 30.5),
    DirectionClosure("c", 0, 10, ""),
)


def test_scenario_is_read_back_unchanged(repository: ScenarioRepository) -> None:
    saved = Scenario(
        "Mëngjesi", 600, 42, FLOWS, RESTRICTIONS, status=ScenarioStatus.READY
    )
    repository.save(saved)
    found = repository.find_by_id(saved.id)

    assert (found.id, found.version) == (saved.id, 1)
    assert (found.name, found.duration_s, found.random_seed) == ("Mëngjesi", 600, 42)
    assert found.status is ScenarioStatus.READY
    assert found.traffic_flows == FLOWS
    assert found.restrictions == RESTRICTIONS


def test_saving_again_updates_the_scenario(repository: ScenarioRepository) -> None:
    scenario = Scenario("Morning", traffic_flows=FLOWS)
    repository.save(scenario)
    scenario.change_details("Evening", 1200, 7)
    scenario.remove_flow(0)
    repository.save(scenario)

    (found,) = repository.find_all()
    assert (found.name, found.duration_s, found.random_seed) == ("Evening", 1200, 7)
    assert found.traffic_flows == FLOWS[1:]
    assert found.version == 2


def test_old_copy_cannot_overwrite_a_newer_change(
    repository: ScenarioRepository,
) -> None:
    scenario = Scenario("Morning")
    repository.save(scenario)
    first = repository.find_by_id(scenario.id)
    second = repository.find_by_id(scenario.id)
    first.add_flow(FLOWS[0])
    repository.save(first)
    second.mark_ready()

    with pytest.raises(RuntimeError, match="already changed"):
        repository.save(second)
    found = repository.find_by_id(scenario.id)
    assert found.status is ScenarioStatus.DRAFT
    assert found.traffic_flows == FLOWS[:1]


def test_scenarios_are_listed_from_the_oldest(repository: ScenarioRepository) -> None:
    for name in ("Morning", "Evening"):
        repository.save(Scenario(name))

    assert [scenario.name for scenario in repository.find_all()] == [
        "Morning",
        "Evening",
    ]


def test_unknown_scenario_is_not_found(repository: ScenarioRepository) -> None:
    assert repository.find_by_id(999) is None
