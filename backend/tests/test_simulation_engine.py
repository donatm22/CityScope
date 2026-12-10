import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from threading import Event
from unittest.mock import Mock

import pytest
import sumolib

from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.business.simulation import (
    SimulationEngine,
    SumoInputBuilder,
    SumoInputBundle,
    SumoTraciEngine,
    run_simulation,
)


@pytest.fixture
def engine():
    fake = Mock(spec=SimulationEngine)
    fake.step.side_effect = range(1, 901)
    return fake


@pytest.mark.parametrize("duration", [5, 10, 25, 900])
def test_progress_in_simulated_seconds(engine, duration):
    updates = []
    bundle = Mock(spec=SumoInputBundle)
    assert run_simulation(engine, bundle, duration, updates.append)
    assert updates == [*range(10, duration, 10), duration]
    engine.start.assert_called_once_with(bundle)
    assert engine.step.call_count == duration
    engine.close.assert_called_once()


def test_cancel_between_updates(engine):
    cancel = Event()

    def step():
        cancel.set()
        return 1

    engine.step.side_effect = step
    progress = Mock()
    assert not run_simulation(engine, Mock(), 60, progress, cancel)
    progress.assert_not_called()
    engine.step.assert_called_once()
    engine.close.assert_called_once()


def test_cancel_before_start(engine):
    cancel = Event()
    cancel.set()
    assert not run_simulation(engine, Mock(), 60, Mock(), cancel)
    engine.start.assert_not_called()


def test_step_failure_closes_engine(engine):
    engine.step.side_effect = RuntimeError("Disconnected")
    with pytest.raises(RuntimeError, match="Disconnected"):
        run_simulation(engine, Mock(), 60, Mock())
    engine.close.assert_called_once()


def test_connection_failure_stops_sumo(tmp_path, monkeypatch):
    process = Mock()
    process.poll.return_value = None
    process.wait.side_effect = [subprocess.TimeoutExpired("sumo", 0.35), 0]
    monkeypatch.setattr(subprocess, "Popen", Mock(return_value=process))
    monkeypatch.setattr("traci.connect", Mock(side_effect=ConnectionError))
    monkeypatch.setattr(sumolib.miscutils, "getFreeSocketPort", lambda: 12345)
    bundle = SumoInputBundle(tmp_path, tmp_path, tmp_path / "input" / "test.sumocfg")
    engine = SumoTraciEngine()
    with pytest.raises(ConnectionError):
        engine.start(bundle)
    engine.close()
    process.terminate.assert_called_once()
    assert process.wait.call_count == 2


def test_traci_runs_generated_inputs(tmp_path: Path):
    generator = shutil.which(sumolib.checkBinary("netgenerate"))
    if not generator or not shutil.which(sumolib.checkBinary("sumo")):
        pytest.skip("SUMO and netgenerate are required")
    network = tmp_path / "grid.net.xml"
    subprocess.run(
        [generator, "--grid", "--grid.number", "4", "--output-file", network],
        check=True,
        timeout=30,
    )
    bundle = (
        SumoInputBuilder(network, tmp_path, 25, 42)
        .with_demand([TrafficFlow("A1B1", "C1D1", 360, 0, 25)])
        .with_restrictions([])
        .build()
    )
    engine = SumoTraciEngine()
    updates = []
    assert run_simulation(engine, bundle, 25, updates.append)
    assert updates == [10, 20, 25]
    output = tmp_path / "output"
    assert ET.parse(output / "tripinfo.xml").find("tripinfo") is not None
    assert ET.parse(output / "routes.xml").find("vehicle/route").get("exitTimes")
    assert ET.parse(output / "positions.xml").find("timestep/vehicle") is not None
    with pytest.raises(RuntimeError, match="not running"):
        engine.step()
