import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VehiclePosition:
    vehicle_id: str
    x: float
    y: float
    angle_deg: float
    speed_mps: float


@dataclass(frozen=True)
class PlaybackFrame:
    time_s: float
    vehicles: list[VehiclePosition]


def read_playback(path: Path, from_s: int, to_s: int) -> list[PlaybackFrame]:
    frames = []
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
                    VehiclePosition(
                        vehicle.attrib["id"],
                        float(vehicle.attrib["x"]),
                        float(vehicle.attrib["y"]),
                        float(vehicle.attrib["angle"]),
                        float(vehicle.attrib["speed"]),
                    )
                    for vehicle in element.findall("vehicle")
                ]
                frames.append(PlaybackFrame(time, vehicles))
            root.remove(element)
    return frames
