import xml.etree.ElementTree as ET
from pathlib import Path


def read_route_times(path: Path, duration_s: int) -> dict[str, list[tuple[str, float]]]:
    times = {}
    with path.open("rb") as source:
        events = ET.iterparse(source, events=("start", "end"))
        _, root = next(events)
        for event, vehicle in events:
            if event != "end" or vehicle.tag != "vehicle":
                continue
            route = vehicle.find("route")
            if route is None:
                raise ValueError("Missing vehicle route")
            edges = route.attrib["edges"].split()
            exits = route.attrib["exitTimes"].split()
            if len(edges) != len(exits):
                raise ValueError("Expected one exit time per edge")
            start = float(vehicle.attrib["depart"])
            segments = []
            for edge, value in zip(edges, exits, strict=True):
                end = float(value)
                if end == -1:
                    if 0 <= start < duration_s:
                        segments.append((edge, duration_s - start))
                    break
                if not 0 <= start <= end <= duration_s:
                    raise ValueError("Invalid segment exit time")
                segments.append((edge, end - start))
                start = end
            times[vehicle.attrib["id"]] = segments
            root.clear()
    return times
