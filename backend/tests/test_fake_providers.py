import pytest
from fakes import FakeScenarioProvider, FakeSimulationResultsProvider

from cityscope.business.scenarios import ScenarioSnapshot
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.simulation import RunInfo, RunStatus, TripRecord


def make_snapshot(scenario_id: int = 1) -> ScenarioSnapshot:
    return ScenarioSnapshot(scenario_id, "Morning commute", 900, 42, (), ())


def make_run(status: RunStatus) -> RunInfo:
    return RunInfo("run-1", 1, status, "prishtina", 900, 42, "abc")


def test_ready_scenario_is_served() -> None:
    provider = FakeScenarioProvider()
    snapshot = make_snapshot()
    provider.add_scenario(snapshot)

    assert provider.get_snapshot(1) == snapshot
    assert provider.get_summary(1).name == "Morning commute"
    assert provider.get_summary(1).status is ScenarioStatus.READY


@pytest.mark.parametrize("status", [ScenarioStatus.DRAFT, ScenarioStatus.ARCHIVED])
def test_snapshot_needs_a_ready_scenario(status: ScenarioStatus) -> None:
    provider = FakeScenarioProvider()
    provider.add_scenario(make_snapshot(), status)

    assert provider.get_summary(1).status is status
    with pytest.raises(ValueError):
        provider.get_snapshot(1)


def test_unknown_scenario_is_rejected() -> None:
    provider = FakeScenarioProvider()

    with pytest.raises(ValueError):
        provider.get_snapshot(1)
    with pytest.raises(ValueError):
        provider.get_summary(1)


def test_completed_run_can_be_read_more_than_once() -> None:
    provider = FakeSimulationResultsProvider()
    run = make_run(RunStatus.COMPLETED)
    trip = TripRecord("v1", "CAR", 0, 60, 500, 60, 5, 1, True)
    provider.add_run(run, [trip])

    assert provider.get_run_info("run-1") == run
    assert list(provider.iter_trip_records("run-1")) == [trip]
    assert list(provider.iter_trip_records("run-1")) == [trip]


def test_trips_need_a_completed_run() -> None:
    provider = FakeSimulationResultsProvider()
    provider.add_run(make_run(RunStatus.RUNNING))

    assert provider.get_run_info("run-1").status is RunStatus.RUNNING
    with pytest.raises(ValueError):
        provider.iter_trip_records("run-1")


def test_unknown_run_is_rejected() -> None:
    provider = FakeSimulationResultsProvider()

    with pytest.raises(ValueError):
        provider.get_run_info("run-1")
    with pytest.raises(ValueError):
        provider.iter_trip_records("run-1")
