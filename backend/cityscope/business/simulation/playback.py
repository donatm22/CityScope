import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from pyproj import Proj


@dataclass(frozen=True)
class VehiclePosition:
    vehicle_id: str
    x: float
    y: float
    angle_deg: float
    speed_mps: float
    longitude: float | None = None
    latitude: float | None = None


@dataclass(frozen=True)
class PlaybackFrame:
    time_s: float
    vehicles: list[VehiclePosition]


def _projection(run_dir: Path) -> Callable | None:
    try:
        config = run_dir / "input" / "simulation.sumocfg"
        network = ET.parse(config).find("input/net-file")
        if network is None:
            return None
        with (config.parent / network.attrib["value"]).open("rb") as source:
            for _, element in ET.iterparse(source, events=("start",)):
                if element.tag == "location":
                    params = element.attrib["projParameter"]
                    if params in {"!", "-", "."}:
                        return None
                    project = Proj(params)
                    offset_x, offset_y = map(
                        float, element.attrib["netOffset"].split(",")
                    )
                    return lambda x, y: project(
                        x - offset_x, y - offset_y, inverse=True
                    )
                if element.tag == "edge":
                    break
    except FileNotFoundError:
        return None
    return None


def _position(vehicle: ET.Element, project: Callable | None) -> VehiclePosition:
    x, y = float(vehicle.attrib["x"]), float(vehicle.attrib["y"])
    lon, lat = project(x, y) if project else (None, None)
    return VehiclePosition(
        vehicle.attrib["id"],
        x,
        y,
        float(vehicle.attrib["angle"]),
        float(vehicle.attrib["speed"]),
        lon,
        lat,
    )


def read_playback(path: Path, from_s: int, to_s: int) -> list[PlaybackFrame]:
    frames = []
    project = _projection(path.parent.parent)
    with path.open("rb") as source:
        events = ET.iterparse(source, events=("start", "end"))
        _, root = next(events)
        for event, element in events:
            if event != "end" or element.tag != "timestep":
                continue
            time = float(element.attrib["time"])
            if time >= to_s:
                break
            if time >= from_s:
                vehicles = [
                    _position(vehicle, project)
                    for vehicle in element.findall("vehicle")
                ]
                frames.append(PlaybackFrame(time, vehicles))
            root.remove(element)
    return frames
