from pathlib import Path

import pytest

from cityscope.business.scenarios import ScenarioSnapshot
from cityscope.business.scenarios.restriction import Restriction
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.business.simulation import RunStatus, SimulationRun
from cityscope.data.database import Database
from cityscope.data.simulation import RunRepository


@pytest.fixture
def run() -> SimulationRun:
    snapshot = ScenarioSnapshot(
        scenario_id=1,
        name="Closure",
        duration_s=900,
        seed=42,
        traffic_flows=(TrafficFlow("a", "b", 120, 0, 900),),
        restrictions=(Restriction("c", 60, 540, "Road works"),),
    )
    return SimulationRun(snapshot, "prishtina")


def test_complete_run(run: SimulationRun) -> None:
    assert run.status is RunStatus.QUEUED
    with pytest.raises(ValueError):
        run.start_running()
    run.prepare()
    with pytest.raises(ValueError):
        run.cancel()
    run.start_running()
    run.update_progress(10)
    for invalid in (9, 901, float("nan")):
        with pytest.raises(ValueError):
            run.update_progress(invalid)
    assert run.simulated_time_s == 10
    run.complete()
    info = run.to_run_info()
    assert info.status is RunStatus.COMPLETED
    assert info.simulated_time_s == info.duration_s == 900
    assert info.random_seed == 42
    assert info.started_at <= info.finished_at
    with pytest.raises(ValueError):
        run.cancel()


@pytest.mark.parametrize("running", [True, False])
def test_failure_is_terminal(run: SimulationRun, running: bool) -> None:
    run.prepare()
    if running:
        run.start_running()
    run.fail("SUMO stopped")
    assert run.failure_reason == "SUMO stopped"
    assert run.status is RunStatus.FAILED
    with pytest.raises(ValueError):
        run.complete()


def test_cancel_before_start(run: SimulationRun) -> None:
    run.cancel()
    assert run.status is RunStatus.CANCELLED
    assert run.started_at is None
    with pytest.raises(ValueError):
        run.prepare()


def test_saved_cancellation_survives_stale_progress(run: SimulationRun, tmp_path: Path):
    database = Database(tmp_path / "runs.db")
    repository = RunRepository(database.connect)
    repository.create_tables()
    assert repository.find_by_id(run.run_id) is None
    repository.save(run)
    run.prepare()
    run.start_running()
    run.update_progress(10)
    repository.save(run)

    other = RunRepository(database.connect)
    loaded = other.find_by_id(run.run_id)
    assert loaded == run
    assert loaded.to_run_info() == run.to_run_info()
    loaded.cancel()
    other.save(loaded)
    run.update_progress(20)
    with pytest.raises(RuntimeError, match="Stale"):
        repository.save(run)
    assert repository.find_by_id(run.run_id) == loaded
