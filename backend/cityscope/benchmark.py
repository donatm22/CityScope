"""Measure QS-B1 on the bundled Prishtina network with the real SUMO engine."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient

from cityscope.business.scenarios.restriction import DirectionClosure
from cityscope.business.scenarios.scenario import Scenario
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.data.database import Database
from cityscope.data.scenarios import ScenarioRepository
from cityscope.demo import run_and_wait
from cityscope.main import create_app


def main() -> int:
    network = Path(__file__).resolve().parents[1] / "network" / "prishtina.net.xml"
    scenario = Scenario(
        "Agim Ramadani closure",
        900,
        42,
        [TrafficFlow("670811719#0", "135210330#2", 360, 0, 900)],
        [DirectionClosure("135210330#1", 60, 540, "Road works")],
        status=ScenarioStatus.READY,
    )
    with TemporaryDirectory() as folder:
        root = Path(folder)
        db = Database(root / "benchmark.db")
        app = create_app(db, network_file=network, runs_dir=root / "runs")
        with TestClient(app) as client:
            ScenarioRepository(db.connect).save(scenario)
            start = perf_counter()
            run_and_wait(client, scenario.id)
            elapsed = perf_counter() - start

    passed = elapsed <= 120
    result = {
        "simulated_s": scenario.duration_s,
        "wall_s": round(elapsed, 3),
        "target_s": 120,
        "passed": passed,
    }
    print(json.dumps(result))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
