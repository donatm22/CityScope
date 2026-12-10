"""Checks that the simulation module (M2) can use a real scenario from M1."""

import xml.etree.ElementTree as ET
from pathlib import Path

from cityscope.business.scenarios import ScenarioService
from cityscope.business.scenarios.restriction_factory import (
    RestrictionSpec,
    RestrictionType,
)
from cityscope.business.scenarios.scenario_validator import ScenarioValidator
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.business.simulation import SimulationRun, SumoInputBuilder
from cityscope.data.database import Database
from cityscope.data.scenarios import ScenarioRepository
from cityscope.data.simulation import RunRepository
from tests.fakes import FakeRoadNetwork

NETWORK = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}


def test_ready_scenario_becomes_a_run_with_sumo_files(tmp_path: Path) -> None:
    database = Database(tmp_path / "test.db")
    scenarios = ScenarioRepository(database.connect)
    runs = RunRepository(database.connect)
    scenarios.create_tables()
    runs.create_tables()
    service = ScenarioService(scenarios, ScenarioValidator(FakeRoadNetwork(NETWORK)))

    scenario_id = service.create_scenario("Closure", 900, 42).id
    service.add_flow(scenario_id, TrafficFlow("a", "d", 300, 0, 900, "BUS"))
    service.add_restriction(
        scenario_id,
        RestrictionSpec(
            RestrictionType.DIRECTION_CLOSURE, "b", 60, 540, "road work", ("BUS",)
        ),
    )
    service.add_restriction(
        scenario_id,
        RestrictionSpec(
            RestrictionType.SPEED_REDUCTION, "c", 0, 900, new_speed_limit_kmh=36.0
        ),
    )
    assert service.validate(scenario_id).errors == ()

    run = SimulationRun(service.get_snapshot(scenario_id), "prishtina")
    runs.save(run)
    # Editing the scenario later must not change the saved run.
    service.remove_restriction(scenario_id, 0)
    snapshot = runs.find_by_id(run.run_id).snapshot
    assert snapshot == run.snapshot

    files = SumoInputBuilder.from_snapshot(
        snapshot, _network_file(tmp_path), tmp_path / "run"
    ).build()
    flow = ET.parse(files.routes_file).find("flow")
    assert (flow.get("from"), flow.get("to")) == ("a", "d")
    additional = ET.parse(files.additional_file)
    assert additional.find("rerouter/interval/closingReroute").get("id") == "b"
    assert additional.find("variableSpeedSign/step").get("speed") == "10.0"


def _network_file(folder: Path) -> Path:
    net = ET.Element("net")
    for segment_id, next_ids in NETWORK.items():
        edge = ET.SubElement(net, "edge", id=segment_id)
        ET.SubElement(edge, "lane", id=f"{segment_id}_0")
        for next_id in next_ids:
            ET.SubElement(net, "connection", {"from": segment_id, "to": next_id})
    path = folder / "network.net.xml"
    ET.ElementTree(net).write(path, encoding="utf-8")
    return path
