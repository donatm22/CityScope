import shutil
import subprocess
from queue import Queue
from threading import Event
from time import monotonic
from unittest.mock import Mock

import pytest
import sumolib

from cityscope.business.scenarios import ScenarioSnapshot
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.business.simulation import (
    RunEventPublisher,
    RunExecutor,
    RunStatus,
    SimulationRun,
    SumoTraciEngine,
)
from cityscope.data.database import Database
from cityscope.data.simulation import RunRepository


def make_run():
    flow = TrafficFlow("A1B1", "C1D1", 360, 0, 25)
    return SimulationRun(ScenarioSnapshot(1, "Test", 25, 42, (flow,), ()), "grid")


@pytest.fixture
def setup_runs(tmp_path):
    repo = RunRepository(Database(tmp_path / "runs.db").connect)
    repo.create_tables()
    network = tmp_path / "grid.net.xml"
    network.write_text(
        '<net><edge id="A1B1"><lane id="a"/></edge>'
        '<edge id="C1D1"><lane id="c"/></edge></net>',
        encoding="utf-8",
    )
    publisher = RunEventPublisher()
    finished = Queue()
    listener = Mock()

    def record(info):
        assert repo.find_by_id(info.run_id).to_run_info() == info
        finished.put(info)

    listener.on_run_finished.side_effect = record
    publisher.subscribe(listener)
    return repo, publisher, network, tmp_path, finished


def test_limit_queue_cancellation_and_progress(setup_runs):
    repo, publisher, network, root, finished = setup_runs
    ready = Queue()
    release = Event()
    closed = Queue()

    class Engine:
        def start(self, bundle):
            self.run_id = bundle.config_file.parent.parent.name
            self.seconds = 0

        def step(self):
            if self.seconds == 10:
                ready.put(self.run_id)
                assert release.wait(10)
            self.seconds += 1
            return self.seconds

        def close(self):
            closed.put(self.run_id)

    executor = RunExecutor(repo, publisher, network, root, Engine)
    first, second, third = make_run(), make_run(), make_run()
    try:
        for run in (first, second, third):
            executor.execute(run)
        assert {ready.get(timeout=5), ready.get(timeout=5)} == {
            first.run_id,
            second.run_id,
        }
        assert repo.find_by_id(first.run_id).simulated_time_s == 10
        assert repo.find_by_id(third.run_id).status == RunStatus.QUEUED
        assert executor.cancel(third.run_id)
        assert finished.get(timeout=2).run_id == third.run_id
        assert repo.find_by_id(third.run_id).status == RunStatus.CANCELLED
        assert not (root / third.run_id).exists()
        assert executor.cancel(first.run_id)
    finally:
        release.set()
        executor.shutdown()
    assert {closed.get_nowait(), closed.get_nowait()} == {first.run_id, second.run_id}
    results = {
        info.run_id: info.status
        for info in (finished.get_nowait(), finished.get_nowait())
    }
    assert results == {
        first.run_id: RunStatus.CANCELLED,
        second.run_id: RunStatus.COMPLETED,
    }
    assert finished.empty()
    assert not executor.cancel(second.run_id)


def test_preparation_failure_is_persisted(setup_runs):
    repo, publisher, _network, root, finished = setup_runs
    executor = RunExecutor(repo, publisher, root / "missing.xml", root)
    run = make_run()
    executor.execute(run)
    executor.shutdown()
    assert finished.get_nowait().status == RunStatus.FAILED
    assert "missing.xml" in repo.find_by_id(run.run_id).failure_reason


def test_sumo_crash_is_isolated_and_reported_within_five_seconds(setup_runs):
    generator = shutil.which(sumolib.checkBinary("netgenerate"))
    if not generator or not shutil.which(sumolib.checkBinary("sumo")):
        pytest.skip("SUMO and netgenerate are required")
    repo, publisher, network, root, finished = setup_runs
    subprocess.run(
        [generator, "--grid", "--grid.number", "4", "--output-file", network],
        check=True,
        timeout=30,
    )
    crashed, healthy = make_run(), make_run()
    stopped = Queue()
    ready = Event()
    resume = Event()

    class TestEngine(SumoTraciEngine):
        def start(self, bundle):
            self.run_id = bundle.config_file.parent.parent.name
            super().start(bundle)

        def step(self):
            if self.run_id == crashed.run_id:
                assert ready.wait(10)
                stopped.put(monotonic())
                self._process.kill()
                self._process.wait(timeout=2)
            else:
                ready.set()
                assert resume.wait(60)
            return super().step()

    executor = RunExecutor(repo, publisher, network, root, TestEngine)
    try:
        executor.execute(healthy)
        assert ready.wait(45)
        executor.execute(crashed)
        start = stopped.get(timeout=45)
        failure = finished.get(timeout=5)
        assert monotonic() - start < 5
        assert failure.run_id == crashed.run_id
        assert failure.status == RunStatus.FAILED
        assert repo.find_by_id(crashed.run_id).failure_reason
    finally:
        resume.set()
        executor.shutdown()
    assert finished.get_nowait().status == RunStatus.COMPLETED
    assert repo.find_by_id(healthy.run_id).simulated_time_s == 25
