from collections.abc import Collection


class FakeRoadNetwork:
    """RoadNetwork with the segments and connections given by the test."""

    def __init__(self, connections: dict[str, list[str]]) -> None:
        self._connections = connections

    def get_segment(self, segment_id: str) -> str:
        if segment_id not in self._connections:
            raise ValueError(f"Unknown segment: {segment_id}")
        return segment_id

    def has_route(
        self, origin_id: str, destination_id: str, closed_segment_ids: Collection[str]
    ) -> bool:
        visited = set(closed_segment_ids)
        waiting = [origin_id]
        while waiting:
            segment_id = waiting.pop()
            if segment_id in visited:
                continue
            if segment_id == destination_id:
                return True
            visited.add(segment_id)
            waiting += self._connections[segment_id]
        return False
