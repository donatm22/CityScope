"""Checks that finished simulations (M2) are analyzed and compared by M3."""

import shutil
import subprocess
from pathlib import Path
from time import monotonic, sleep
from typing import Any

import pytest
import sumolib
from fastapi.testclient import TestClient

from cityscope.business.scenarios.restriction import DirectionClosure, Restriction
from cityscope.business.scenarios.scenario import Scenario
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.business.simulation import run_executor
from cityscope.data.database import Database
from cityscope.data.scenarios import ScenarioRepository
from cityscope.main import create_app

RUNS = "/api/simulation/runs"
ANALYSIS = "/api/analysis"


def save_scenario(database: Database, name: str, *restrictions: Restriction) -> int:
    flow = TrafficFlow("A1B1", "C1D1", 360, 0, 60)
    scenario = Scenario(
        name, 300, 42, [flow], restrictions, status=ScenarioStatus.READY
    )
    ScenarioRepository(database.connect).save(scenario)
    return scenario.id


def run_and_wait_for_report(client: TestClient, scenario_id: int) -> dict[str, Any]:
    run = client.post(RUNS, json={"scenario_id": scenario_id}).json()
    deadline = monotonic() + 45
    while monotonic() < deadline:
        report = client.get(f"{ANALYSIS}/runs/{run['run_id']}")
        if report.status_code == 200:
            return report.json()
        assert report.status_code == 409
        status = client.get(f"{RUNS}/{run['run_id']}").json()["status"]
        assert status not in {"FAILED", "CANCELLED"}
        sleep(0.05)
    pytest.fail("The run was not analyzed")


def test_finished_run_is_analyzed_without_a_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    network = tmp_path / "net.xml"
    network.write_text(
        '<net><edge id="A1B1"><lane id="a"/></edge>'
        '<edge id="C1D1"><lane id="c"/></edge></net>',
        encoding="utf-8",
    )

    def write_results(engine, bundle, duration, progress, cancel) -> None:
        output = bundle.config_file.parent.parent / "output"
        output.mkdir()
        (output / "tripinfo.xml").write_text(
            '<tripinfos><tripinfo id="1" vType="CAR" depart="0" arrival="20" '
            'routeLength="200" duration="20" timeLoss="0" waitingTime="0"/></tripinfos>',
            encoding="utf-8",
        )
        (output / "routes.xml").write_text(
            '<routes><vehicle id="1" depart="0">'
            '<route edges="A1B1 C1D1" exitTimes="15 20"/></vehicle></routes>',
            encoding="utf-8",
        )

    monkeypatch.setattr(run_executor, "run_simulation", write_results)
    database = Database(tmp_path / "test.db")
    app = create_app(database, network_file=network, runs_dir=tmp_path / "runs")
    with TestClient(app) as client:
        report = run_and_wait_for_report(client, save_scenario(database, "Normal"))

    assert report["values"] == {
        "average_speed_kmh": 36.0,
        "average_travel_time_s": 20.0,
    }
    assert report["segment_times"] == {"A1B1": 15.0, "C1D1": 5.0}


def test_closure_is_compared_with_the_baseline_in_sumo(tmp_path: Path) -> None:
    generator = shutil.which(sumolib.checkBinary("netgenerate"))
    if not generator or not shutil.which(sumolib.checkBinary("sumo")):
        pytest.skip("SUMO and netgenerate are required")
    network = tmp_path / "grid.net.xml"
    subprocess.run(
        [generator, "--grid", "--grid.number", "4", "--output-file", network],
        check=True,
        timeout=30,
    )
    database = Database(tmp_path / "test.db")
    app = create_app(database, network_file=network, runs_dir=tmp_path / "runs")
    with TestClient(app) as client:
        # The closed segment is on the direct way, so vehicles need a detour.
        closure = DirectionClosure("B1C1", 0, 300, "road work")
        baseline = run_and_wait_for_report(client, save_scenario(database, "Normal"))
        variant = run_and_wait_for_report(
            client, save_scenario(database, "Closure", closure)
        )
        response = client.post(
            f"{ANALYSIS}/comparisons",
            json={"baseline_id": baseline["run_id"], "variant_id": variant["run_id"]},
        )
        assert response.status_code == 201
        comparison = response.json()
        export = client.get(f"{ANALYSIS}/comparisons/{comparison['id']}/export")

    assert "B1C1" in baseline["segment_times"]
    assert "B1C1" not in variant["segment_times"]
    assert comparison["title"] == "Normal / Closure"
    assert comparison["comparability"] == "FULL"
    assert comparison["deltas"]["average_travel_time_s"] > 0
    assert export.text.startswith("kpi,baseline,variant,delta,delta_percent")
