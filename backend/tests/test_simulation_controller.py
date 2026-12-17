import shutil
import subprocess
from threading import Event
from time import monotonic, sleep

import pytest
import sumolib
from fastapi.testclient import TestClient

from cityscope.business.scenarios.scenario import Scenario
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.business.simulation import run_executor
from cityscope.data.database import Database
from cityscope.data.scenarios import ScenarioRepository
from cityscope.main import create_app

RUNS = "/api/simulation/runs"


def save_scenario(database, status=ScenarioStatus.READY, origin="A1B1", target="C1D1"):
    scenario = Scenario(
        "Grid", 60, 42, [TrafficFlow(origin, target, 360, 0, 60)], status=status
    )
    ScenarioRepository(database.connect).save(scenario)
    return scenario.id


def wait_for_status(client, url, expected):
    deadline = monotonic() + 45
    while monotonic() < deadline:
        response = client.get(url)
        assert response.status_code == 200
        info = response.json()
        if info["status"] == expected:
            return info
        assert info["status"] not in {"COMPLETED", "CANCELLED", "FAILED"}, info
        sleep(0.05)
    pytest.fail(f"Run did not reach {expected}")


def test_start_progress_and_playback_with_sumo(tmp_path):
    generator = shutil.which(sumolib.checkBinary("netgenerate"))
    if not generator or not shutil.which(sumolib.checkBinary("sumo")):
        pytest.skip("SUMO and netgenerate are required")
    network = tmp_path / "grid.net.xml"
    subprocess.run(
        [generator, "--grid", "--grid.number", "4", "--output-file", network],
        check=True,
        timeout=30,
    )
    database = Database(tmp_path / "cityscope.db")
    with TestClient(
        create_app(database, network_file=network, runs_dir=tmp_path)
    ) as client:
        draft_id = save_scenario(database, ScenarioStatus.DRAFT)
        assert client.post(RUNS, json={"scenario_id": draft_id}).status_code == 400
        response = client.post(RUNS, json={"scenario_id": save_scenario(database)})
        assert response.status_code == 202
        queued = response.json()
        assert queued["status"] == "QUEUED"
        url = f"{RUNS}/{queued['run_id']}"
        assert wait_for_status(client, url, "COMPLETED")["simulated_time_s"] == 60
        response = client.get(f"{url}/playback", params={"from_s": 1, "to_s": 4})
        assert response.status_code == 200
        frames = response.json()["frames"]
        assert [frame["time_s"] for frame in frames] == [1, 2, 3]
        assert frames[0]["vehicles"][0]["vehicle_id"] == "flow_0.0"
        assert client.get(f"{url}/playback?from_s=4&to_s=4").status_code == 400
        assert client.post(f"{url}/cancel").status_code == 409


def test_cancel_running_simulation(tmp_path, monkeypatch):
    network = tmp_path / "net.xml"
    network.write_text(
        '<net><edge id="a"><lane id="a_0"/></edge><edge id="b"><lane id="b_0"/></edge></net>',
        encoding="utf-8",
    )
    entered = Event()

    def controlled_run(engine, bundle, duration, progress, cancel):
        progress(10)
        entered.set()
        assert cancel.wait(8)
        return False

    monkeypatch.setattr(run_executor, "run_simulation", controlled_run)
    database = Database(tmp_path / "cityscope.db")
    with TestClient(
        create_app(database, network_file=network, runs_dir=tmp_path)
    ) as client:
        response = client.post(
            RUNS, json={"scenario_id": save_scenario(database, origin="a", target="b")}
        )
        assert response.status_code == 202
        url = f"{RUNS}/{response.json()['run_id']}"
        assert entered.wait(5)
        assert client.get(url).json()["simulated_time_s"] == 10
        assert client.get(f"{url}/playback?from_s=0&to_s=10").status_code == 409
        assert client.post(f"{url}/cancel").status_code == 202
        assert wait_for_status(client, url, "CANCELLED")["simulated_time_s"] == 10


def test_missing_network_and_unknown_run(tmp_path):
    with TestClient(create_app(Database(tmp_path / "cityscope.db"))) as client:
        assert client.post(RUNS, json={"scenario_id": 1}).status_code == 503
        assert client.get(f"{RUNS}/missing").status_code == 404
        assert client.post(f"{RUNS}/missing/cancel").status_code == 404
        assert (
            client.get(f"{RUNS}/missing/playback?from_s=0&to_s=10").status_code == 404
        )
