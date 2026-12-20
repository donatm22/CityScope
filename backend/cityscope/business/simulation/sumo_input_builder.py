import math
import xml.etree.ElementTree as ET
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from functools import singledispatchmethod
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Self

from cityscope.business.scenarios import ScenarioSnapshot
from cityscope.business.scenarios.restriction import (
    DirectionClosure,
    Restriction,
    SpeedReduction,
)
from cityscope.business.scenarios.traffic_flow import TrafficFlow

_VEHICLE_CLASSES = {"CAR": "passenger", "BUS": "bus", "TRUCK": "truck"}

# City drivers start faster and stop closer than the SUMO defaults. With them
# the network carries more of the traffic that was counted in Prishtina.
_CITY_DRIVER = {
    "accel": "3.0",
    "minGap": "1.5",
    "speedFactor": "normc(1.1,0.1,0.8,1.4)",
}


@dataclass(frozen=True)
class SumoInputBundle:
    routes_file: Path
    additional_file: Path
    config_file: Path


class _RestrictionSchedule:
    def __init__(self) -> None:
        self.speeds: dict[str, dict[int, float]] = defaultdict(dict)
        self.closures: list[DirectionClosure] = []

    @singledispatchmethod
    def add(self, item: Restriction) -> None:
        raise TypeError("Specify DirectionClosure or SpeedReduction")

    @add.register
    def _add_speed(self, item: SpeedReduction) -> None:
        limit = item.new_speed_limit_kmh
        if not math.isfinite(limit) or limit <= 0:
            raise ValueError("Speed limit must be positive and finite")
        steps = self.speeds[item.segment_id]
        steps[item.start_s] = limit / 3.6
        steps[item.end_s] = -1

    @add.register
    def _add_closure(self, item: DirectionClosure) -> None:
        if not set(item.exempt_classes).issubset(_VEHICLE_CLASSES):
            raise ValueError("Unsupported exempt vehicle class")
        self.closures.append(item)


class SumoInputBuilder:
    def __init__(self, network_file: Path, run_dir: Path, duration_s: int, seed: int):
        self.network_file = network_file.resolve()
        self.run_dir = run_dir.resolve()
        self.duration_s = duration_s
        self.seed = seed
        self._flows: tuple[TrafficFlow, ...] | None = None
        self._restrictions: tuple[Restriction, ...] | None = None

    @classmethod
    def from_snapshot(
        cls, snapshot: ScenarioSnapshot, network_file: Path, run_dir: Path
    ) -> Self:
        builder = cls(network_file, run_dir, snapshot.duration_s, snapshot.seed)
        builder.with_demand(snapshot.traffic_flows)
        builder.with_restrictions(snapshot.restrictions)
        return builder

    def with_demand(self, flows: Iterable[TrafficFlow]) -> Self:
        self._flows = tuple(flows)
        return self

    def with_restrictions(self, restrictions: Iterable[Restriction]) -> Self:
        self._restrictions = tuple(restrictions)
        return self

    def build(self) -> SumoInputBundle:
        if not self._flows or self._restrictions is None:
            raise ValueError("Provide traffic demand and restrictions before building")

        network = ET.parse(self.network_file)
        lanes = {
            edge.attrib["id"]: [lane.attrib["id"] for lane in edge.findall("lane")]
            for edge in network.findall("edge")
            if edge.get("function", "normal") == "normal"
        }
        routes = self._routes(self._flows, lanes)
        additional = self._additional(self._restrictions, lanes, network)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        destination = self.run_dir / "input"
        bundle = SumoInputBundle(
            destination / "traffic.rou.xml",
            destination / "restrictions.add.xml",
            destination / "simulation.sumocfg",
        )
        with TemporaryDirectory(dir=self.run_dir) as temp:
            staging = Path(temp) / "input"
            staging.mkdir()
            for path, root in (
                (bundle.routes_file, routes),
                (bundle.additional_file, additional),
                (bundle.config_file, self._config(bundle)),
            ):
                ET.indent(root)
                ET.ElementTree(root).write(
                    staging / path.name, encoding="utf-8", xml_declaration=True
                )
            staging.rename(destination)
        return bundle

    def _routes(
        self, flows: tuple[TrafficFlow, ...], lanes: dict[str, list[str]]
    ) -> ET.Element:
        routes = ET.Element("routes")
        for name in sorted({flow.vehicle_class for flow in flows}):
            if name not in _VEHICLE_CLASSES:
                raise ValueError(f"Unsupported vehicle class: {name}")
            driver = _CITY_DRIVER if name == "CAR" else {}
            ET.SubElement(
                routes, "vType", id=name, vClass=_VEHICLE_CLASSES[name], **driver
            )

        for index, flow in enumerate(sorted(flows, key=lambda item: item.begin_s)):
            if (
                not 0 <= flow.begin_s < flow.end_s <= self.duration_s
                or flow.vehicles_per_hour <= 0
            ):
                raise ValueError("Invalid traffic flow interval or rate")
            if not lanes.get(flow.origin_edge_id) or not lanes.get(
                flow.destination_edge_id
            ):
                raise ValueError("Unknown origin or destination edge")
            ET.SubElement(
                routes,
                "flow",
                {
                    "id": f"flow_{index}",
                    "type": flow.vehicle_class,
                    "from": flow.origin_edge_id,
                    "to": flow.destination_edge_id,
                    "begin": str(flow.begin_s),
                    "end": str(flow.end_s),
                    "vehsPerHour": str(flow.vehicles_per_hour),
                    # Cars are already driving when they enter the map.
                    "departLane": "best",
                    "departSpeed": "max",
                },
            )
        return routes

    def _additional(
        self,
        restrictions: tuple[Restriction, ...],
        lanes: dict[str, list[str]],
        network: ET.ElementTree,
    ) -> ET.Element:
        root = ET.Element("additional")
        last_end: dict[str, int] = {}
        schedule = _RestrictionSchedule()
        for item in sorted(restrictions, key=lambda entry: entry.start_s):
            edge = item.segment_id
            if not lanes.get(edge):
                raise ValueError(f"Unknown restricted edge: {edge}")
            if (
                not last_end.get(edge, 0)
                <= item.start_s
                < item.end_s
                <= self.duration_s
            ):
                raise ValueError(f"Invalid or overlapping restrictions on {edge}")
            last_end[edge] = item.end_s
            schedule.add(item)

        for edge, steps in schedule.speeds.items():
            sign = ET.SubElement(
                root,
                "variableSpeedSign",
                id=f"speed_{edge}",
                lanes=" ".join(lanes[edge]),
            )
            for time, speed in steps.items():
                ET.SubElement(sign, "step", time=str(time), speed=str(speed))
        if schedule.closures:
            _add_closures(root, schedule.closures, network, lanes)
        return root

    def _config(self, bundle: SumoInputBundle) -> ET.Element:
        config = ET.Element("configuration")
        inputs = ET.SubElement(config, "input")
        ET.SubElement(inputs, "net-file", value=str(self.network_file))
        ET.SubElement(inputs, "route-files", value=bundle.routes_file.name)
        ET.SubElement(inputs, "additional-files", value=bundle.additional_file.name)
        time = ET.SubElement(config, "time")
        ET.SubElement(time, "begin", value="0")
        ET.SubElement(time, "end", value=str(self.duration_s))
        random = ET.SubElement(config, "random_number")
        ET.SubElement(random, "seed", value=str(self.seed))
        routing = ET.SubElement(config, "routing")
        ET.SubElement(routing, "device.rerouting.mode", value="8")
        # Some drivers look for a faster route every two minutes, like with a phone.
        ET.SubElement(routing, "device.rerouting.probability", value="0.6")
        ET.SubElement(routing, "device.rerouting.period", value="120")
        ET.SubElement(routing, "device.rerouting.adaptation-steps", value="60")
        return config


def _add_closures(
    root: ET.Element,
    closures: list[DirectionClosure],
    network: ET.ElementTree,
    lanes: dict[str, list[str]],
) -> None:
    closed_edges = {item.segment_id for item in closures}
    triggers = _detour_edges(closed_edges, network, lanes)
    rerouter = ET.SubElement(
        root,
        "rerouter",
        id="closures",
        edges=" ".join(sorted(triggers or closed_edges)),
    )
    times = sorted({t for item in closures for t in (item.start_s, item.end_s)})
    for begin, end in pairwise(times):
        active = [item for item in closures if item.start_s <= begin < item.end_s]
        if not active:
            continue
        interval = ET.SubElement(rerouter, "interval", begin=str(begin), end=str(end))
        for item in active:
            allowed = " ".join(_VEHICLE_CLASSES[name] for name in item.exempt_classes)
            permissions = {"allow": allowed} if allowed else {"disallow": "all"}
            ET.SubElement(interval, "closingReroute", id=item.segment_id, **permissions)


def _detour_edges(
    closed_edges: set[str], network: ET.ElementTree, lanes: dict[str, list[str]]
) -> set[str]:
    """Return the edges where drivers must learn about the closures.

    A ramp that only leads to a closed road has no other way out, so drivers
    must already know it at the junction before the ramp.
    """

    targets = defaultdict(set)
    sources = defaultdict(set)
    for link in network.findall("connection"):
        origin, target = link.get("from"), link.get("to")
        if origin in lanes and target in lanes:
            targets[origin].add(target)
            sources[target].add(origin)

    blocked = set(closed_edges)
    pending = list(closed_edges)
    triggers = set()
    while pending:
        for origin in sources[pending.pop()]:
            triggers.add(origin)
            if origin not in blocked and targets[origin] <= blocked:
                blocked.add(origin)
                pending.append(origin)
    return triggers
