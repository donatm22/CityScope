import argparse
from collections import deque
from pathlib import Path
from time import monotonic, sleep

import sumolib
from fastapi.testclient import TestClient

from cityscope.business.scenarios.restriction import DirectionClosure
from cityscope.business.scenarios.scenario import Scenario
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.data.database import Database
from cityscope.data.scenarios import ScenarioRepository
from cityscope.main import create_app


def outgoing(edge):
    return (
        target
        for target, connections in edge.getOutgoing().items()
        if any(
            link.getFromLane().allows("passenger")
            and link.getToLane().allows("passenger")
            for link in connections
        )
    )


def detour_exists(origin, destination, closed):
    pending = deque([origin])
    visited = {origin, closed}
    while pending:
        edge = pending.popleft()
        if edge == destination:
            return True
        for target in outgoing(edge):
            if target not in visited:
                visited.add(target)
                pending.append(target)
    return False


def select_route(network_file):
    network = sumolib.net.readNet(str(network_file))
    for closed in network.getEdges():
        if "agim ramadani" not in closed.getName().casefold():
            continue
        for origin in closed.getIncoming():
            if closed not in outgoing(origin):
                continue
            for destination in outgoing(closed):
                if origin == destination:
                    continue
                route, _ = network.getShortestPath(
                    origin, destination, vClass="passenger"
                )
                if (
                    route
                    and closed in route
                    and detour_exists(origin, destination, closed)
                ):
                    return origin.getID(), destination.getID(), closed.getID()
    raise ValueError(
        "No Agim Ramadani segment with a car detour found. Check street names and network coverage."
    )


def run_and_wait(client, scenario_id):
    response = client.post("/api/simulation/runs", json={"scenario_id": scenario_id})
    response.raise_for_status()
    run_id = response.json()["run_id"]
    deadline = monotonic() + 180
    while monotonic() < deadline:
        report = client.get(f"/api/analysis/runs/{run_id}")
        if report.status_code != 409:
            report.raise_for_status()
            return report.json()
        status = client.get(f"/api/simulation/runs/{run_id}").json()["status"]
        if status in {"FAILED", "CANCELLED"}:
            raise RuntimeError(f"Simulation {run_id} ended as {status}")
        sleep(0.5)
    raise TimeoutError(f"KPI report unavailable for run {run_id}")


def main():
    parser = argparse.ArgumentParser(
        description="Compare a baseline with an Agim Ramadani closure."
    )
    parser.add_argument("network", type=Path)
    parser.add_argument("--output", type=Path, default=Path("runs/agim-ramadani-demo"))
    args = parser.parse_args()

    origin, destination, closed = select_route(args.network)
    args.output.mkdir(parents=True, exist_ok=True)
    database = Database(args.output / "demo.db")
    repository = ScenarioRepository(database.connect)
    app = create_app(
        database, network_file=args.network, runs_dir=args.output / "simulations"
    )
    flow = TrafficFlow(origin, destination, 360, 0, 900)
    baseline = Scenario("Baseline", 900, 42, [flow], status=ScenarioStatus.READY)
    variant = Scenario(
        "Agim Ramadani closure",
        900,
        42,
        [flow],
        [DirectionClosure(closed, 60, 540, "Demo closure")],
        status=ScenarioStatus.READY,
    )

    with TestClient(app) as client:
        print(
            f"Route {origin} -> {destination}, closing {closed} from 60 s to 540 s",
            flush=True,
        )
        repository.save(baseline)
        repository.save(variant)
        base_report = run_and_wait(client, baseline.id)
        variant_report = run_and_wait(client, variant.id)
        response = client.post(
            "/api/analysis/comparisons",
            json={
                "baseline_id": base_report["run_id"],
                "variant_id": variant_report["run_id"],
            },
        )
        response.raise_for_status()
        comparison = response.json()
        export = client.get(f"/api/analysis/comparisons/{comparison['id']}/export")
        export.raise_for_status()
        csv_path = args.output / "comparison.csv"
        csv_path.write_bytes(export.content)

    print(f"Baseline run {base_report['run_id']}")
    print(f"Closure run {variant_report['run_id']}")
    print(f"Comparison {comparison['id']} ({comparison['comparability']})")
    for key, value in base_report["values"].items():
        print(f"{key}: {value:.2f} -> {variant_report['values'][key]:.2f}")
    print(f"CSV: {csv_path.resolve()}")


if __name__ == "__main__":
    main()
