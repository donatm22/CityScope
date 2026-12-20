from unittest.mock import Mock

import pytest

from cityscope.business.scenarios import ScenarioSnapshot
from cityscope.business.simulation import SimulationRun
from cityscope.business.simulation.simulation_service import RunConflict, SimulationService
from cityscope.data.database import Database
from cityscope.data.simulation import RunRepository


@pytest.fixture
def runs(tmp_path):
    repository = RunRepository(Database(tmp_path / "runs.db").connect)
    repository.create_tables()
    run = SimulationRun(ScenarioSnapshot(1, "Grid", 25, 42, (), ()), "network")
    repository.save(run)
    return SimulationService(repository, tmp_path), repository, run


def test_run_lookup_and_status_guard(runs):
    service, _, run = runs
    assert service.get_run_info(run.run_id) == run.to_run_info()
    with pytest.raises(ValueError, match="Unknown run"):
        service.get_run_info("missing")
    with pytest.raises(ValueError, match="not COMPLETED"):
        list(service.iter_trip_records(run.run_id))


def test_join_trips_by_vehicle_id_not_file_order(runs, tmp_path):
    service, repository, run = runs
    run.prepare()
    run.start_running()
    run.complete()
    repository.save(run)
    output = tmp_path / run.run_id / "output"
    output.mkdir(parents=True)
    (output / "routes.xml").write_text(
        """<routes>
        <vehicle id="2" depart="20"><route edges="c" exitTimes="-1"/></vehicle>
        <vehicle id="1" depart="0"><route edges="a b" exitTimes="5 15"/></vehicle>
    </routes>""",
        encoding="utf-8",
    )
    (output / "tripinfo.xml").write_text(
        """<tripinfos>
        <tripinfo id="1" vType="BUS" depart="0" arrival="15" routeLength="80"
                  duration="15" timeLoss="2" waitingTime="0"/>
        <tripinfo id="2" vType="CAR" depart="20" arrival="-1" routeLength="25"
                  duration="5" timeLoss="1" waitingTime="0"/>
    </tripinfos>""",
        encoding="utf-8",
    )
    first, second = service.iter_trip_records(run.run_id)
    assert first.finished and first.segment_times == [("a", 5), ("b", 10)]
    assert not second.finished and second.segment_times == [("c", 5)]


def test_missing_vehicle_route_identifies_the_incomplete_measurement(runs, tmp_path):
    service, repository, run = runs
    run.prepare()
    run.start_running()
    run.complete()
    repository.save(run)
    output = tmp_path / run.run_id / "output"
    output.mkdir(parents=True)
    (output / "routes.xml").write_text("<routes/>")
    (output / "tripinfo.xml").write_text(
        '<tripinfos><tripinfo id="bus1" vType="BUS" depart="0" arrival="10" '
        'routeLength="20" duration="10" timeLoss="0" waitingTime="0"/></tripinfos>'
    )
    with pytest.raises(ValueError, match="Missing route measurements for vehicle bus1"):
        list(service.iter_trip_records(run.run_id))


def test_cancel_during_preparation_is_rejected_before_dispatch(runs, tmp_path):
    _, repository, run = runs
    run.prepare()
    repository.save(run)
    executor = Mock()
    service = SimulationService(repository, tmp_path, executor=executor)
    with pytest.raises(RunConflict, match="cannot be cancelled"):
        service.cancel_run(run.run_id)
    executor.cancel.assert_not_called()
    assert service.get_run_info(run.run_id) == run.to_run_info()
