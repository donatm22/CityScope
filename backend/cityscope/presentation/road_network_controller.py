from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from cityscope.business.common.road_network import RoadNetworkService, TrafficRoute


class RouteResponse(BaseModel):
    segment_ids: tuple[str, ...]


class RoadNetworkController:
    """REST endpoints for the roads that scenarios can use."""

    def __init__(self, network: RoadNetworkService) -> None:
        self._network = network
        self.router = APIRouter(prefix="/api/road-network", tags=["road network"])
        self.router.add_api_route(
            "/segments", network.segments_geojson, methods=["GET"]
        )
        self.router.add_api_route("/traffic", self.get_normal_traffic, methods=["GET"])
        self.router.add_api_route("/route", self.find_route, methods=["GET"])

    def get_normal_traffic(self) -> tuple[TrafficRoute, ...]:
        """Return the estimated traffic of today for every period of the day."""

        return self._network.normal_traffic

    def find_route(self, origin_id: str, destination_id: str) -> RouteResponse:
        """Return the fastest route: 404 if there is none."""

        try:
            segment_ids = self._network.find_route(origin_id, destination_id)
        except ValueError as error:
            raise HTTPException(404, str(error)) from error
        return RouteResponse(segment_ids=segment_ids)
