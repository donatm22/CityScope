from collections.abc import Collection
from typing import Protocol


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
