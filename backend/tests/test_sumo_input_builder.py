import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from cityscope.business.scenarios import ScenarioSnapshot
from cityscope.business.scenarios.restriction import (
    DirectionClosure,
    Restriction,
    SpeedReduction,
)
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from cityscope.business.simulation import SimulationRun, SumoInputBuilder
from cityscope.data.database import Database
from cityscope.data.simulation import RunRepository


@pytest.fixture
def builder(tmp_path: Path) -> SumoInputBuilder:
    network = tmp_path / "road network.net.xml"
    network.write_text(
        """<net>
        <edge id="a"><lane id="a_0"/></edge>
        <edge id="b"><lane id="b_0"/><lane id="b_1"/></edge>
        <edge id="c"><lane id="c_0"/></edge>
        <connection from="a" to="b"/>
        <connection from="b" to="c"/>
        </net>""",
        encoding="utf-8",
    )
    return SumoInputBuilder(network, tmp_path / "run", 900, 42).with_demand(
        [TrafficFlow("a", "c", 120, 0, 900)]
    )


def test_baseline_routes_and_configuration(builder: SumoInputBuilder):
    builder.with_demand(
        [
            TrafficFlow("a", "c", 90, 100, 300, "TRUCK"),
            TrafficFlow("a", "c", 500, 0, 900),
            TrafficFlow("a", "b", 30, 60, 120, "BUS"),
        ]
    )
    bundle = builder.with_restrictions([]).build()
    routes = ET.parse(bundle.routes_file)
    assert [flow.get("begin") for flow in routes.findall("flow")] == ["0", "60", "100"]
    assert routes.find("flow").get("vehsPerHour") == "500"
    assert {v.get("id"): v.get("vClass") for v in routes.findall("vType")} == {
        "CAR": "passenger",
        "BUS": "bus",
        "TRUCK": "truck",
    }
    assert len(ET.parse(bundle.additional_file).getroot()) == 0
    config = ET.parse(bundle.config_file)
    assert config.find("input/net-file").get("value") == str(builder.network_file)
    assert config.find("input/route-files").get("value") == bundle.routes_file.name
    assert (
        config.find("input/additional-files").get("value")
        == bundle.additional_file.name
    )
    assert config.find("time/end").get("value") == "900"
    assert config.find("random_number/seed").get("value") == "42"


def test_closure_and_speed_strategies_share_a_segment(builder: SumoInputBuilder):
    bundle = builder.with_restrictions([
        DirectionClosure("b", 60, 120, "Closure"),
        SpeedReduction("b", 120, 180, "Reopening", 18),
    ]).build()
    root = ET.parse(bundle.additional_file)
    interval = root.find("rerouter/interval")
    assert (interval.get("begin"), interval.get("end")) == ("60", "120")
    assert interval.find("closingReroute").get("id") == "b"
    steps = root.findall("variableSpeedSign/step")
    assert [(step.get("time"), step.get("speed")) for step in steps] == [
        ("120", "5.0"), ("180", "-1")
    ]


def test_speed_changes_restore_both_lanes(builder: SumoInputBuilder):
    bundle = builder.with_restrictions(
        [
            SpeedReduction("b", 120, 180, "Road works", 18),
            SpeedReduction("b", 60, 120, "Road works", 36),
        ]
    ).build()
    sign = ET.parse(bundle.additional_file).find("variableSpeedSign")
    assert sign.get("lanes") == "b_0 b_1"
    assert [(int(step.get("time")), float(step.get("speed"))) for step in sign] == [
        (60, 10),
        (120, 5),
        (180, -1),
    ]


def test_simultaneous_closures_share_a_rerouter(builder: SumoInputBuilder):
    bundle = builder.with_restrictions(
        [
            DirectionClosure("b", 60, 540, "Road works", ("BUS",)),
            DirectionClosure("c", 90, 120, "Road works"),
        ]
    ).build()
    rerouter = ET.parse(bundle.additional_file).find("rerouter")
    assert rerouter.get("edges") == "a b"
    assert [(i.get("begin"), i.get("end")) for i in rerouter] == [
        ("60", "90"),
        ("90", "120"),
        ("120", "540"),
    ]
    assert [item.attrib for item in rerouter[1]] == [
        {"id": "b", "allow": "bus"},
        {"id": "c", "disallow": "all"},
    ]


def test_drivers_learn_about_a_closure_before_a_ramp(tmp_path: Path):
    network = tmp_path / "ramp.net.xml"
    edges = "".join(
        f'<edge id="{name}"><lane id="{name}_0"/></edge>'
        for name in ("road", "detour", "ramp", "roundabout")
    )
    network.write_text(
        f"""<net>{edges}
        <connection from="road" to="detour"/>
        <connection from="road" to="ramp"/>
        <connection from="ramp" to="roundabout"/>
        </net>""",
        encoding="utf-8",
    )
    builder = SumoInputBuilder(network, tmp_path / "run", 900, 42)
    bundle = (
        builder.with_demand([TrafficFlow("road", "detour", 120, 0, 900)])
        .with_restrictions([DirectionClosure("roundabout", 60, 540, "Road works")])
        .build()
    )

    rerouter = ET.parse(bundle.additional_file).find("rerouter")
    assert rerouter.get("edges") == "ramp road"


def test_base_restriction_needs_a_concrete_type(builder: SumoInputBuilder):
    with pytest.raises(TypeError, match="DirectionClosure"):
        builder.with_restrictions([Restriction("a", 0, 60, "Unknown type")]).build()


@pytest.mark.parametrize(
    "flow",
    [
        TrafficFlow("missing", "c", 120, 0, 900),
        TrafficFlow("a", "c", 0, 0, 900),
        TrafficFlow("a", "c", 120, 60, 60),
        TrafficFlow("a", "c", 120, 0, 900, "UNKNOWN"),
    ],
)
def test_invalid_traffic_flow(builder: SumoInputBuilder, flow: TrafficFlow):
    with pytest.raises(ValueError):
        builder.with_demand([flow]).with_restrictions([]).build()
    assert not builder.run_dir.exists()


@pytest.mark.parametrize(
    "restrictions",
    [
        [DirectionClosure("missing", 0, 60, "")],
        [DirectionClosure("a", 0, 901, "")],
        [SpeedReduction("b", 0, 60, "", 0)],
        [DirectionClosure("b", 0, 60, ""), SpeedReduction("b", 59, 120, "", 30)],
    ],
)
def test_invalid_input_leaves_no_bundle(builder: SumoInputBuilder, restrictions):
    with pytest.raises(ValueError):
        builder.with_restrictions(restrictions).build()
    assert not (builder.run_dir / "input").exists()


def test_restrictions_survive_storage(tmp_path: Path):
    snapshot = ScenarioSnapshot(
        1,
        "Variant",
        900,
        42,
        (TrafficFlow("a", "c", 120, 0, 900),),
        (
            DirectionClosure("a", 60, 540, "Closure"),
            DirectionClosure("b", 60, 540, "Closure", ("BUS",)),
            SpeedReduction("c", 60, 540, "Slow", 18),
        ),
    )
    run = SimulationRun(snapshot, "grid")
    repository = RunRepository(Database(tmp_path / "runs.db").connect)
    repository.create_tables()
    repository.save(run)
    assert repository.find_by_id(run.run_id).snapshot == snapshot


def test_sumo_reroutes_cars_and_exempts_buses(tmp_path: Path):
    binaries = os.path.join(os.environ.get("SUMO_HOME", ""), "bin")
    search_path = os.pathsep.join([os.environ.get("PATH", ""), binaries])
    sumo = shutil.which("sumo", path=search_path)
    netgenerate = shutil.which("netgenerate", path=search_path)
    if not sumo or not netgenerate:
        pytest.skip("SUMO and netgenerate are required")

    network = tmp_path / "grid.net.xml"
    subprocess.run(
        [
            netgenerate,
            "--grid",
            "--grid.number",
            "4",
            "--default.lanenumber",
            "2",
            "--output-file",
            network,
        ],
        check=True,
        timeout=30,
    )
    snapshot = ScenarioSnapshot(
        1,
        "Closure",
        150,
        42,
        (
            TrafficFlow("A1B1", "C1D1", 120, 0, 140),
            TrafficFlow("A1B1", "C1D1", 120, 0, 140, "BUS"),
        ),
        (
            DirectionClosure("B1C1", 0, 100, "Road works", ("BUS",)),
            SpeedReduction("A1B1", 5, 30, "Slow", 18),
        ),
    )
    bundle = SumoInputBuilder.from_snapshot(snapshot, network, tmp_path).build()
    output = tmp_path / "routes.xml"
    subprocess.run(
        [
            sumo,
            "-c",
            bundle.config_file,
            "--vehroute-output",
            output,
            "--vehroute-output.last-route",
            "--vehroute-output.write-unfinished",
            "--no-step-log",
        ],
        check=True,
        timeout=30,
    )
    routes = {
        v.get("id"): v.find("route").get("edges").split()
        for v in ET.parse(output).findall("vehicle")
    }
    assert "B1C1" not in routes["flow_0.0"]
    assert "B1C1" in routes["flow_1.0"]
    assert "B1C1" in routes["flow_0.4"]
