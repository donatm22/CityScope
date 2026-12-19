"""Estimate the traffic in Prishtina today from the counts that the city made in 2017.

Run it again after every change of the network, with SUMO in PATH:

    python -m cityscope.traffic_estimate network/prishtina.net.xml
"""

import argparse
import json
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise, product
from math import dist, exp, hypot, inf
from pathlib import Path
from tempfile import TemporaryDirectory

import sumolib

from cityscope.business.common.road_network import Period, traffic_file

# Registered cars in Kosovo grew from 273 862 in 2017 to 411 372 in 2024
# (Agency of Statistics, Transport Statistics 2024, table 3). With the 8.5 % a
# year of 2021-2024 that gives 484 000 cars, or 1.77 times more, in 2026.
GROWTH_SINCE_2017 = 1.75
COUNTED_HOURS = 12


@dataclass(frozen=True)
class PeriodProfile:
    """How an hour differs from the average counted hour. These are assumptions."""

    load: float
    inbound_share: float
    # Weights of the trips into the city, out of it, inside it and through it.
    into: float
    out: float
    inside: float
    through: float


# Midday is lower than the counts suggest. With more cars the simulated streets
# jam the whole day, and then a closure can no longer be compared.
PROFILES = {
    Period.MORNING: PeriodProfile(1.25, 0.65, 1.0, 0.35, 0.3, 0.5),
    Period.MIDDAY: PeriodProfile(0.6, 0.5, 0.7, 0.7, 0.4, 0.5),
    Period.EVENING: PeriodProfile(1.25, 0.35, 0.35, 1.0, 0.3, 0.5),
}


@dataclass(frozen=True)
class CountStation:
    """Vehicles in both directions from 06:00 to 18:00 in spring 2017."""

    street: str
    position: tuple[float, float]
    vehicles: int


# Pristina Sustainable Urban Mobility Plan (2019), page 26. The text gives Bill
# Klinton and Fehmi Lladrovci. The others are the middle of a range on the map
# in figure 9.
COUNT_STATIONS = (
    CountStation("Bulevardi Bill Klinton", (21.1512, 42.6539), 48_000),
    CountStation("Fehmi Lladrovci", (21.1600, 42.6475), 33_000),
    CountStation("Lidhja e Pejës", (21.1425, 42.6514), 45_000),
    CountStation("Jusuf Gërvalla", (21.1525, 42.6490), 45_000),
    CountStation("Bulevardi Bill Klinton", (21.1575, 42.6555), 25_000),
    CountStation("Dëshmorët e Kombit", (21.1590, 42.6530), 25_000),
    CountStation("Agim Ramadani", (21.1650, 42.6645), 25_000),
    CountStation("Bardhosh Gërvalla", (21.1420, 42.6550), 25_000),
    CountStation("Ahmet Krasniqi", (21.1500, 42.6605), 25_000),
    CountStation("Rruga B", (21.1720, 42.6485), 25_000),
    CountStation("Tirana", (21.1530, 42.6600), 15_000),
    CountStation("UÇK", (21.1600, 42.6655), 15_000),
    CountStation("Ilir Konushevci", (21.1640, 42.6680), 15_000),
)
_STATION_RADIUS_M = 60

# How many cars an hour a lane carries between junctions, by SUMO priority.
# More drivers than that cannot pass: they take another street or another hour.
_LANE_CAPACITY = {13: 1300, 12: 900, 11: 800, 10: 600}
_LINK_CAPACITY = 1400
_SIDE_STREET_CAPACITY = 300
# A left turn waits for the cars that come from the front.
_LEFT_TURN_CAPACITY = 300
_LEFT_TURN_WITH_LIGHTS_CAPACITY = 400
# In the rush hour more drivers come than the counted streets can carry.
_OVERLOAD = 1.15

MAX_ROUTES = 300
_MIN_TRIP_M = 600
_FIT_ROUNDS = 150

_CENTER = (21.1625, 42.6600)
_CENTER_RADIUS_M = 900
_ZONE_M = 300
# SUMO priorities: residential and unclassified streets, where trips start and end.
_SIDE_STREETS = (3, 4)
# How much traffic enters on a road (trunk, primary, secondary, tertiary).
_ENTRY_WEIGHTS = {13: 8, 12: 4, 11: 2, 10: 1}


@dataclass(frozen=True)
class CountTarget:
    """How many cars an hour should pass a station in one direction."""

    street: str
    inbound: bool
    segment_ids: frozenset[str]
    vehicles_per_hour: float


@dataclass(frozen=True)
class Trip:
    kind: str
    weight: float
    segment_ids: tuple[str, ...]


class TrafficEstimator:
    """Finds trips whose numbers agree with the counted streets."""

    def __init__(self, network_file: Path) -> None:
        self._network_file = network_file
        self._net = sumolib.net.readNet(str(network_file))
        self._edges = [edge for edge in self._net.getEdges() if edge.allows("passenger")]
        self._trips = self._possible_trips()
        self._limits = {
            place: self._limit(place)
            for trip in self._trips
            for place in _places(trip)
        }

    def estimate(self) -> list[dict]:
        """Return the same trips for every period, with other numbers of cars."""

        totals = defaultdict(float)
        for period in Period:
            for trip, vehicles in self._fit(self._trips, period):
                totals[trip] += vehicles
        # Keep the biggest trips, then fit again without the small ones.
        trips = sorted(totals, key=lambda trip: (-totals[trip], trip.segment_ids))
        trips = trips[:MAX_ROUTES]
        numbers = {period: dict(self._fit(trips, period)) for period in Period}
        return [
            {
                "origin_edge_id": trip.segment_ids[0],
                "destination_edge_id": trip.segment_ids[-1],
                "vehicles_per_hour": {
                    period.value: max(1, round(numbers[period][trip])) for period in Period
                },
                "segment_ids": trip.segment_ids,
            }
            for trip in trips
        ]

    def _limit(self, place: str | tuple[str, str]) -> float:
        """Return how many cars an hour can use a segment or a turn."""

        if isinstance(place, str):
            return _capacity(self._net.getEdge(place)) * _OVERLOAD
        origin, target = (self._net.getEdge(edge_id) for edge_id in place)
        links = origin.getOutgoing()[target]
        if all(link.getDirection() != "l" for link in links):
            return inf
        if links[0].getTLSID():
            return _LEFT_TURN_WITH_LIGHTS_CAPACITY * len(links)
        return _LEFT_TURN_CAPACITY * len(links)

    def _fit(self, trips: list[Trip], period: Period) -> list[tuple[Trip, float]]:
        """Scale the trips, station by station, until the counts agree.

        No segment and no turn gets more cars than its limit.
        """

        targets = self.targets(period)
        numbers = [trip.weight * getattr(PROFILES[period], trip.kind) for trip in trips]
        passing = [
            [
                index
                for index, trip in enumerate(trips)
                if not target.segment_ids.isdisjoint(trip.segment_ids)
            ]
            for target in targets
        ]
        users = defaultdict(list)
        for index, trip in enumerate(trips):
            for place in _places(trip):
                if self._limits[place] < inf:
                    users[place].append(index)

        counted = sum(sum(numbers[index] for index in indexes) for indexes in passing)
        if counted:
            scale = sum(target.vehicles_per_hour for target in targets) / counted
            numbers = [vehicles * scale for vehicles in numbers]
        full = set()
        for round_number in range(_FIT_ROUNDS):
            for target, indexes in zip(targets, passing, strict=True):
                now = sum(numbers[index] for index in indexes)
                if now:
                    factor = target.vehicles_per_hour / now
                    for index in indexes:
                        numbers[index] *= factor
            # Only a few places are ever full, so look for new ones now and then.
            last = round_number == _FIT_ROUNDS - 1
            for place in users if last or round_number % 15 == 0 else sorted(full, key=str):
                now = sum(numbers[index] for index in users[place])
                if now > self._limits[place]:
                    full.add(place)
                    for index in users[place]:
                        numbers[index] *= self._limits[place] / now
        return list(zip(trips, numbers, strict=True))

    def targets(self, period: Period) -> tuple[CountTarget, ...]:
        """Return the counts for today, split into the two directions."""

        profile = PROFILES[period]
        center = self._net.convertLonLat2XY(*_CENTER)
        targets = []
        for station in COUNT_STATIONS:
            both = station.vehicles / COUNTED_HOURS * GROWTH_SINCE_2017 * profile.load
            for inbound, edges in self._station_edges(station, center).items():
                share = profile.inbound_share if inbound else 1 - profile.inbound_share
                capacity = max(_capacity(edge) for edge in edges)
                targets.append(
                    CountTarget(
                        station.street,
                        inbound,
                        frozenset(edge.getID() for edge in edges),
                        min(both * share, capacity * _OVERLOAD),
                    )
                )
        return tuple(targets)

    def _station_edges(self, station: CountStation, center) -> dict[bool, list]:
        """Return the segments at the station in the direction of the center or not."""

        position = self._net.convertLonLat2XY(*station.position)
        directions = defaultdict(list)
        for edge in self._edges:
            if edge.getName() == station.street and _STATION_RADIUS_M >= min(
                _distance(position, start, end) for start, end in _lines(edge)
            ):
                start, end = edge.getShape()[0], edge.getShape()[-1]
                directions[dist(end, center) < dist(start, center)].append(edge)
        return directions

    def _possible_trips(self) -> list[Trip]:
        main = [edge for edge in self._edges if edge.getPriority() in _ENTRY_WEIGHTS]
        entries = {edge: _entry_weight(edge) for edge in main if _is_entry(edge)}
        exits = {edge: _entry_weight(edge) for edge in main if _is_exit(edge)}
        zones = self._zones()

        pairs = []
        for origins, destinations, kind in (
            (entries, zones, "into"),
            (zones, exits, "out"),
            (zones, zones, "inside"),
            (entries, exits, "through"),
        ):
            for origin, destination in product(origins, destinations):
                # A trip that only turns around is not real traffic.
                if origin.getFromNode() != destination.getToNode() and origin != destination:
                    weight = origins[origin] * destinations[destination]
                    pairs.append((kind, weight, origin.getID(), destination.getID()))

        routes = self._routes([pair[2:] for pair in pairs])
        return [
            Trip(kind, weight, route)
            for (kind, weight, *_), route in zip(pairs, routes, strict=True)
            if self._length(route) >= _MIN_TRIP_M
        ]

    def _routes(self, pairs: list[tuple[str, str]]) -> list[tuple[str, ...]]:
        """Return the routes that SUMO gives to the drivers, or () without a route."""

        trips = ET.Element("routes")
        ET.SubElement(trips, "vType", id="CAR", vClass="passenger")
        for index, (origin, destination) in enumerate(pairs):
            attributes = {"id": str(index), "type": "CAR", "depart": "0"}
            ET.SubElement(trips, "trip", attributes, to=destination, **{"from": origin})
        with TemporaryDirectory() as temp:
            trips_file = Path(temp) / "trips.xml"
            routes_file = Path(temp) / "routes.xml"
            ET.ElementTree(trips).write(trips_file, encoding="utf-8")
            subprocess.run(
                [
                    sumolib.checkBinary("duarouter"),
                    "--net-file",
                    self._network_file,
                    "--route-files",
                    trips_file,
                    "--output-file",
                    routes_file,
                    "--ignore-errors",
                    "--no-warnings",
                    "--no-step-log",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            found = {
                int(vehicle.get("id")): tuple(vehicle.find("route").get("edges").split())
                for vehicle in ET.parse(routes_file).findall("vehicle")
            }
        return [found.get(index, ()) for index in range(len(pairs))]

    def _length(self, segment_ids: Iterable[str]) -> float:
        return sum(self._net.getEdge(edge_id).getLength() for edge_id in segment_ids)

    def _zones(self) -> dict:
        """Return one side street for every part of the city, and its weight."""

        center = self._net.convertLonLat2XY(*_CENTER)
        zones = {}
        for edge in self._edges:
            if edge.getPriority() not in _SIDE_STREETS or not edge.getName():
                continue
            if _is_entry(edge) or _is_exit(edge):
                continue
            x, y = edge.getShape()[0]
            cell = (int(x // _ZONE_M), int(y // _ZONE_M))
            if cell not in zones or edge.getLength() > zones[cell].getLength():
                zones[cell] = edge
        return {
            edge: 1 + 4 * exp(-((dist(edge.getShape()[0], center) / _CENTER_RADIUS_M) ** 2))
            for edge in zones.values()
        }


def _is_entry(edge) -> bool:
    """Tell if cars can only come onto this edge from outside the network."""

    return not any(
        other.allows("passenger") and other.getFromNode() != edge.getToNode()
        for other in edge.getFromNode().getIncoming()
    )


def _is_exit(edge) -> bool:
    """Tell if cars can only leave the network from this edge."""

    return not any(
        other.allows("passenger") and other.getToNode() != edge.getFromNode()
        for other in edge.getToNode().getOutgoing()
    )


def _capacity(edge) -> float:
    if edge.getPriority() in _SIDE_STREETS:
        return _SIDE_STREET_CAPACITY * edge.getLaneNumber()
    lane = _LANE_CAPACITY.get(edge.getPriority(), _LINK_CAPACITY)
    return lane * edge.getLaneNumber()


def _entry_weight(edge) -> int:
    return _ENTRY_WEIGHTS[edge.getPriority()] * edge.getLaneNumber()


def _length(edges: Iterable) -> float:
    return sum(edge.getLength() for edge in edges)


def _lines(edge) -> Iterable[tuple]:
    return pairwise(edge.getShape())


def _distance(point, start, end) -> float:
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = dx * dx + dy * dy
    along = ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / length if length else 0
    along = min(1, max(0, along))
    return hypot(point[0] - start[0] - along * dx, point[1] - start[1] - along * dy)


def _places(trip: Trip) -> Iterable[str | tuple[str, str]]:
    """Return the segments and the turns of a trip."""

    yield from trip.segment_ids
    yield from pairwise(trip.segment_ids)


def main() -> None:
    parser = argparse.ArgumentParser(description="Estimate the traffic for a network.")
    parser.add_argument("network", type=Path)
    network_file = parser.parse_args().network

    estimator = TrafficEstimator(network_file)
    routes = estimator.estimate()
    lines = ",\n".join(json.dumps(route, separators=(",", ":")) for route in routes)
    traffic_file(network_file).write_text(f"[\n{lines}\n]\n", encoding="utf-8")

    for period in Period:
        total = sum(route["vehicles_per_hour"][period] for route in routes)
        print(f"{period.value}: {len(routes)} routes, {total} cars an hour")
        for target in estimator.targets(period):
            now = sum(
                route["vehicles_per_hour"][period]
                for route in routes
                if not target.segment_ids.isdisjoint(route["segment_ids"])
            )
            direction = "in" if target.inbound else "out"
            print(f"  {target.street} {direction}: {now} of {target.vehicles_per_hour:.0f}")


if __name__ == "__main__":
    main()
