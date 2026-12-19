import json
from collections import deque
from collections.abc import Collection
from dataclasses import dataclass
from enum import StrEnum
from functools import cached_property
from pathlib import Path
from typing import Protocol

import sumolib


class RoadNetwork(Protocol):
    """The part of RoadNetworkService that the scenarios module uses."""

    def get_segment(self, segment_id: str) -> object:
        """Return an existing road segment.

        Raises:
            ValueError: If the segment is unknown.
        """

        ...

    def has_route(
        self, origin_id: str, destination_id: str, closed_segment_ids: Collection[str]
    ) -> bool:
        """Tell if existing segments stay connected without the closed ones.

        There is no route if the origin or the destination is closed.
        """

        ...


class Period(StrEnum):
    """When the normal traffic happens."""

    MORNING = "morning"
    MIDDAY = "midday"
    EVENING = "evening"


@dataclass(frozen=True)
class TrafficRoute:
    """Normal traffic between two places."""

    origin_edge_id: str
    destination_edge_id: str
    vehicles_per_hour: dict[Period, int]
    segment_ids: tuple[str, ...]


def traffic_file(network_file: Path) -> Path:
    """Return the file next to the network with its normal traffic."""

    return network_file.with_name(network_file.name.split(".")[0] + ".traffic.json")


class RoadNetworkService:
    def __init__(self, path: Path) -> None:
        self._traffic_file = traffic_file(path)
        self._net = sumolib.net.readNet(str(path))

    def get_segment(self, segment_id: str):
        try:
            return self._net.getEdge(segment_id)
        except KeyError as error:
            raise ValueError(f"Unknown segment {segment_id}") from error

    def has_route(
        self, origin_id: str, destination_id: str, closed_segment_ids: Collection[str]
    ) -> bool:
        visited = set(closed_segment_ids)
        if origin_id in visited or destination_id in visited:
            return False
        pending = deque([self.get_segment(origin_id)])
        visited.add(origin_id)
        while pending:
            edge = pending.popleft()
            if edge.getID() == destination_id:
                return True
            for target, links in edge.getOutgoing().items():
                if target.getID() not in visited and any(
                    link.getFromLane().allows("passenger")
                    and link.getToLane().allows("passenger")
                    for link in links
                ):
                    pending.append(target)
                    visited.add(target.getID())
        return False

    def find_route(self, origin_id: str, destination_id: str) -> tuple[str, ...]:
        """Return the segments of the fastest route for a car.

        Raises:
            ValueError: If a segment is unknown or there is no route.
        """

        route, _ = self._net.getFastestPath(
            self.get_segment(origin_id),
            self.get_segment(destination_id),
            vClass="passenger",
        )
        if not route:
            raise ValueError(f"No route from {origin_id} to {destination_id}")
        return tuple(edge.getID() for edge in route)

    @cached_property
    def normal_traffic(self) -> tuple[TrafficRoute, ...]:
        """Traffic from `cityscope.traffic_estimate`, or nothing without a file."""

        if not self._traffic_file.exists():
            return ()
        routes = json.loads(self._traffic_file.read_text(encoding="utf-8"))
        return tuple(
            TrafficRoute(
                origin_edge_id=route["origin_edge_id"],
                destination_edge_id=route["destination_edge_id"],
                vehicles_per_hour={
                    Period(period): vehicles
                    for period, vehicles in route["vehicles_per_hour"].items()
                },
                segment_ids=tuple(route["segment_ids"]),
            )
            for route in routes
        )

    def segments_geojson(self) -> dict:
        features = []
        if self._net.hasGeoProj():
            for edge in self._net.getEdges():
                if not edge.allows("passenger"):
                    continue
                features.append(
                    {
                        "type": "Feature",
                        "id": edge.getID(),
                        "properties": {
                            "id": edge.getID(),
                            "name": edge.getName(),
                            "length_m": round(edge.getLength(), 1),
                            "lanes": edge.getLaneNumber(),
                            "priority": edge.getPriority(),
                            "opposite_id": _opposite_id(edge),
                        },
                        "geometry": {
                            "type": "LineString",
                            "coordinates": [
                                self._net.convertXY2LonLat(*point)
                                for point in edge.getShape()
                            ],
                        },
                    }
                )
        return {"type": "FeatureCollection", "features": features}


def _opposite_id(edge) -> str | None:
    """Return the same road in the other direction, if cars can use it."""

    for other in edge.getToNode().getOutgoing():
        if (
            other.getToNode() == edge.getFromNode()
            and other.getName() == edge.getName()
            and other.allows("passenger")
        ):
            return other.getID()
    return None
