import math
from collections.abc import Iterable
from itertools import combinations

from cityscope.business.common import RoadNetwork

from .restriction import DirectionClosure, Restriction, SpeedReduction
from .scenario import Scenario
from .traffic_flow import TrafficFlow
from .validation_report import ValidationReport
from .vehicle_class import VehicleClass

MIN_DURATION_S = 60
MAX_DURATION_S = 3600


class ScenarioValidator:
    """Checks that a scenario can be simulated.

    The ``check_`` methods check one part and return its errors, so that the
    service applies the same rules when the user adds that part.
    """

    def __init__(self, network: RoadNetwork) -> None:
        self._network = network

    def validate(self, scenario: Scenario) -> ValidationReport:
        """Return every error in the scenario, not only the first one."""

        duration_s = scenario.duration_s
        errors = self.check_details(scenario.name, duration_s)
        if not scenario.traffic_flows:
            errors.append("The scenario needs at least one traffic flow")

        restrictions = []
        for number, restriction in enumerate(scenario.restrictions, start=1):
            found = self.check_restriction(restriction, duration_s)
            errors += [f"Restriction {number}: {error}" for error in found]
            if not found:
                restrictions.append(restriction)
        errors += _check_overlaps(scenario.restrictions)

        # Closures with errors are already reported, so they are not used here.
        closures = [item for item in restrictions if isinstance(item, DirectionClosure)]
        for number, flow in enumerate(scenario.traffic_flows, start=1):
            found = self.check_flow(flow, duration_s)
            if not found and not self._always_has_route(flow, closures):
                found = [
                    f"No route from {flow.origin_edge_id} to {flow.destination_edge_id}"
                ]
            errors += [f"Traffic flow {number}: {error}" for error in found]
        return ValidationReport(tuple(errors))

    def check_details(self, name: str, duration_s: int) -> list[str]:
        errors = []
        if not name.strip():
            errors.append("The name is empty")
        if not MIN_DURATION_S <= duration_s <= MAX_DURATION_S:
            errors.append(
                f"The duration must be from {MIN_DURATION_S} to {MAX_DURATION_S} s"
            )
        return errors

    def check_flow(self, flow: TrafficFlow, duration_s: int) -> list[str]:
        errors = self._check_segments(flow.origin_edge_id, flow.destination_edge_id)
        errors += _check_interval(flow.begin_s, flow.end_s, duration_s)
        if flow.vehicles_per_hour <= 0:
            errors.append("The number of vehicles per hour must be positive")
        return errors + _check_vehicle_classes([flow.vehicle_class])

    def check_restriction(self, restriction: Restriction, duration_s: int) -> list[str]:
        errors = self._check_segments(restriction.segment_id)
        errors += _check_interval(restriction.start_s, restriction.end_s, duration_s)
        if isinstance(restriction, DirectionClosure):
            errors += _check_vehicle_classes(restriction.exempt_classes)
        if isinstance(restriction, SpeedReduction):
            limit = restriction.new_speed_limit_kmh
            if not math.isfinite(limit) or limit <= 0:
                errors.append("The speed limit must be positive")
        return errors

    def _check_segments(self, *segment_ids: str) -> list[str]:
        errors = []
        for segment_id in segment_ids:
            try:
                self._network.get_segment(segment_id)
            except ValueError:
                errors.append(f"Unknown road segment {segment_id}")
        return errors

    def _always_has_route(
        self, flow: TrafficFlow, closures: list[DirectionClosure]
    ) -> bool:
        """Check the route when the flow begins and at every later closure.

        Closures after the end of the flow count too, because its last vehicles
        can still be on the road.
        """

        relevant = [
            closure
            for closure in closures
            if flow.vehicle_class not in closure.exempt_classes
        ]
        times = {flow.begin_s} | {
            closure.start_s for closure in relevant if closure.start_s > flow.begin_s
        }
        return all(
            self._network.has_route(
                flow.origin_edge_id,
                flow.destination_edge_id,
                {item.segment_id for item in relevant if item.is_active_at(time)},
            )
            for time in times
        )


def _check_interval(start_s: int, end_s: int, duration_s: int) -> list[str]:
    if 0 <= start_s < end_s <= duration_s:
        return []
    return [f"The time {start_s}-{end_s} s is not inside 0-{duration_s} s"]


def _check_vehicle_classes(names: Iterable[str]) -> list[str]:
    known = set(VehicleClass)
    return [f"Unknown vehicle class {name}" for name in names if name not in known]


def _check_overlaps(restrictions: tuple[Restriction, ...]) -> list[str]:
    return [
        f"Restrictions {first_number} and {second_number} overlap "
        f"on segment {first.segment_id}"
        for (first_number, first), (second_number, second) in combinations(
            enumerate(restrictions, start=1), 2
        )
        if first.segment_id == second.segment_id
        and first.start_s < second.end_s
        and second.start_s < first.end_s
    ]
