import re
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from os import SEEK_END
from pathlib import Path
from typing import BinaryIO

from pyproj import Proj

_TIMESTEP = re.compile(rb'<timestep time="([^"]+)"')
_BLOCK_BYTES = 1 << 20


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
                    return lambda xs, ys: project(
                        [x - offset_x for x in xs],
                        [y - offset_y for y in ys],
                        inverse=True,
                    )
                if element.tag == "edge":
                    break
    except FileNotFoundError:
        return None
    return None


def _frame(timestep: ET.Element, project: Callable | None) -> PlaybackFrame:
    vehicles = timestep.findall("vehicle")
    xs = [float(vehicle.attrib["x"]) for vehicle in vehicles]
    ys = [float(vehicle.attrib["y"]) for vehicle in vehicles]
    longitudes = latitudes = [None] * len(vehicles)
    if project and vehicles:
        # One call for all vehicles is much faster than one for each.
        longitudes, latitudes = project(xs, ys)
    return PlaybackFrame(
        float(timestep.attrib["time"]),
        [
            VehiclePosition(
                vehicle.attrib["id"],
                x,
                y,
                float(vehicle.attrib["angle"]),
                float(vehicle.attrib["speed"]),
                longitude,
                latitude,
            )
            for vehicle, x, y, longitude, latitude in zip(
                vehicles, xs, ys, longitudes, latitudes, strict=True
            )
        ],
    )


def _find_timestep(source: BinaryIO, time_s: int) -> int | None:
    """Return where the first timestep at `time_s` or later starts in the file.

    The timesteps are in order, so a binary search finds it without reading the
    hundreds of megabytes before it.
    """

    start, end = 0, source.seek(0, SEEK_END)
    found = None
    while start < end:
        middle = (start + end) // 2
        source.seek(middle)
        position, time = _next_timestep(source)
        if position is None or position >= end:
            end = middle
        elif time >= time_s:
            found, end = position, middle
        else:
            start = position + 1
    return found


def _next_timestep(source: BinaryIO) -> tuple[int | None, float]:
    position = source.tell()
    for line in source:
        match = _TIMESTEP.search(line)
        if match:
            return position + match.start(), float(match[1])
        position += len(line)
    return None, 0.0


def read_playback(path: Path, from_s: int, to_s: int) -> list[PlaybackFrame]:
    frames = []
    project = _projection(path.parent.parent)
    with path.open("rb") as source:
        start = _find_timestep(source, from_s)
        if start is None:
            return []
        source.seek(start)
        parser = ET.XMLPullParser(events=("start", "end"))
        # The part of the file needs a root element to be valid XML.
        parser.feed(b"<fcd-export>")
        _, root = next(parser.read_events())
        while block := source.read(_BLOCK_BYTES):
            parser.feed(block)
            for event, element in parser.read_events():
                if element.tag != "timestep":
                    continue
                if float(element.attrib["time"]) >= to_s:
                    return frames
                if event == "end":
                    frames.append(_frame(element, project))
                    root.remove(element)
    return frames
