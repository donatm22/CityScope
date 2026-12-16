import math

import pytest

from cityscope.business.scenarios.restriction import (
    DirectionClosure,
    Restriction,
    SpeedReduction,
)
from cityscope.business.scenarios.scenario import Scenario
from cityscope.business.scenarios.scenario_validator import ScenarioValidator
from cityscope.business.scenarios.traffic_flow import TrafficFlow
from tests.fakes import FakeRoadNetwork

FLOW = TrafficFlow("a", "d", 300, 0, 900)


def closure(
    segment_id: str, start_s: int, end_s: int, exempt: tuple[str, ...] = ()
) -> DirectionClosure:
    return DirectionClosure(segment_id, start_s, end_s, "road work", exempt)


def validate(
    network: FakeRoadNetwork,
    *restrictions: Restriction,
    flows: tuple[TrafficFlow, ...] = (FLOW,),
    name: str = "Morning",
    duration_s: int = 900,
) -> tuple[str, ...]:
    scenario = Scenario(name, duration_s, 42, flows, restrictions)
    report = ScenarioValidator(network).validate(scenario)
    assert report.is_valid is (not report.errors)
    return report.errors


def test_correct_scenario_has_no_errors(network: FakeRoadNetwork) -> None:
    reduction = SpeedReduction("a", 0, 900, "school", 30.0)

    assert validate(network, closure("b", 60, 540), reduction) == ()


@pytest.mark.parametrize(
    ("duration_s", "is_valid"), [(59, False), (60, True), (3600, True), (3601, False)]
)
def test_duration_limits(
    network: FakeRoadNetwork, duration_s: int, is_valid: bool
) -> None:
    flow = TrafficFlow("a", "d", 300, 0, 59)
    errors = validate(network, flows=(flow,), duration_s=duration_s)

    assert (errors == ()) is is_valid


def test_name_is_required(network: FakeRoadNetwork) -> None:
    assert validate(network, name="  ") == ("The name is empty",)


def test_at_least_one_flow_is_required(network: FakeRoadNetwork) -> None:
    assert validate(network, flows=()) == (
        "The scenario needs at least one traffic flow",
    )


def test_segments_must_exist(network: FakeRoadNetwork) -> None:
    flow = TrafficFlow("x", "y", 300, 0, 900)

    assert validate(network, closure("z", 60, 540), flows=(flow,)) == (
        "Restriction 1: Unknown road segment z",
        "Traffic flow 1: Unknown road segment x",
        "Traffic flow 1: Unknown road segment y",
    )


@pytest.mark.parametrize(
    ("start_s", "end_s"), [(-1, 60), (60, 60), (540, 60), (60, 901)]
)
def test_times_must_be_inside_the_scenario(
    network: FakeRoadNetwork, start_s: int, end_s: int
) -> None:
    flow = TrafficFlow("a", "d", 300, start_s, end_s)
    errors = validate(network, closure("b", start_s, end_s), flows=(flow,))

    time = f"The time {start_s}-{end_s} s is not inside 0-900 s"
    assert errors == (f"Restriction 1: {time}", f"Traffic flow 1: {time}")


def test_values_that_sumo_rejects_are_errors(network: FakeRoadNetwork) -> None:
    errors = validate(
        network,
        closure("b", 0, 60, ("TRAM",)),
        SpeedReduction("c", 0, 60, "school", 0),
        SpeedReduction("c", 60, 120, "school", math.nan),
        flows=(TrafficFlow("a", "d", 0, 0, 900, "TRAM"),),
    )

    assert errors == (
        "Restriction 1: Unknown vehicle class TRAM",
        "Restriction 2: The speed limit must be positive",
        "Restriction 3: The speed limit must be positive",
        "Traffic flow 1: The number of vehicles per hour must be positive",
        "Traffic flow 1: Unknown vehicle class TRAM",
    )


def test_restrictions_on_one_segment_cannot_overlap(network: FakeRoadNetwork) -> None:
    reduction = SpeedReduction("b", 300, 600, "school", 30.0)

    assert validate(network, closure("b", 60, 301), reduction) == (
        "Restrictions 1 and 2 overlap on segment b",
    )
    assert validate(network, closure("b", 60, 300), reduction) == ()
    assert validate(network, closure("c", 60, 301), reduction) == ()


def test_flow_needs_a_route_during_the_closures(network: FakeRoadNetwork) -> None:
    both_ways = (closure("b", 60, 540), closure("c", 500, 600))

    assert validate(network, *both_ways) == ("Traffic flow 1: No route from a to d",)


def test_closures_at_different_times_leave_a_route(network: FakeRoadNetwork) -> None:
    assert validate(network, closure("b", 60, 300), closure("c", 300, 600)) == ()


def test_exempt_vehicles_can_use_a_closed_segment(network: FakeRoadNetwork) -> None:
    closures = (closure("b", 60, 540, ("BUS",)), closure("c", 60, 540))
    car = TrafficFlow("a", "d", 300, 0, 900, "CAR")
    bus = TrafficFlow("a", "d", 10, 0, 900, "BUS")

    assert validate(network, *closures, flows=(bus, car)) == (
        "Traffic flow 2: No route from a to d",
    )


def test_only_closures_after_the_start_of_the_flow_count(
    network: FakeRoadNetwork,
) -> None:
    block = closure("d", 300, 400)
    before = TrafficFlow("a", "d", 300, 0, 200)
    after = TrafficFlow("a", "d", 300, 400, 900)

    assert validate(network, block, flows=(before, after)) == (
        "Traffic flow 1: No route from a to d",
    )


def test_segments_that_were_never_connected_have_no_route(
    network: FakeRoadNetwork,
) -> None:
    backwards = TrafficFlow("d", "a", 300, 0, 900)

    assert validate(network, flows=(backwards,)) == (
        "Traffic flow 1: No route from d to a",
    )
