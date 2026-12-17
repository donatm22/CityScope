import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path

from .trip_record import TripRecord


def iter_trips(path: Path) -> Iterator[TripRecord]:
    with path.open("rb") as source:
        events = ET.iterparse(source, events=("start", "end"))
        _, root = next(events)
        for event, element in events:
            if event != "end" or element.tag != "tripinfo":
                continue
            data = element.attrib
            arrival = float(data["arrival"])
            yield TripRecord(
                vehicle_id=data["id"],
                vehicle_class=data["vType"],
                depart_s=float(data["depart"]),
                arrival_s=arrival if arrival >= 0 else None,
                route_length_m=float(data["routeLength"]),
                travel_time_s=float(data["duration"]),
                time_loss_s=float(data["timeLoss"]),
                waiting_time_s=float(data["waitingTime"]),
                finished=arrival >= 0 and not data.get("vaporized"),
            )
            root.clear()
