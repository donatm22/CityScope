from collections import deque
from collections.abc import Collection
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


class RoadNetworkService:
    def __init__(self, path: Path) -> None:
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
                        "properties": {"id": edge.getID(), "name": edge.getName()},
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
