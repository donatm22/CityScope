from collections.abc import Callable

import pytest

from cityscope.business.scenarios import ScenarioService
from cityscope.business.scenarios.restriction import DirectionClosure
from cityscope.business.scenarios.restriction_factory import (
    RestrictionSpec,
    RestrictionType,
)
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.traffic_flow import TrafficFlow

FLOW = TrafficFlow("a", "d", 300, 0, 900)


def closure(segment_id: str, start_s: int = 60, end_s: int = 540) -> RestrictionSpec:
    return RestrictionSpec(
        RestrictionType.DIRECTION_CLOSURE, segment_id, start_s, end_s, "road work"
    )


CHANGES: list[Callable[[ScenarioService, int], object]] = [
    lambda service, id: service.update_scenario(id, "Other", 900, 1),
    lambda service, id: service.add_flow(id, FLOW),
    lambda service, id: service.remove_flow(id, 0),
    lambda service, id: service.add_restriction(id, closure("c", 600, 700)),
    lambda service, id: service.remove_restriction(id, 0),
]


@pytest.fixture
def ready_id(service: ScenarioService) -> int:
    scenario_id = service.create_scenario("Morning", 900, 42).id
    service.add_flow(scenario_id, FLOW)
    service.add_restriction(scenario_id, closure("b"))
    assert service.validate(scenario_id).is_valid
    return scenario_id


def test_new_scenario_is_saved_as_an_empty_draft(service: ScenarioService) -> None:
    created = service.create_scenario("Morning", 900, 42)
    found = service.get_scenario(created.id)

    assert (found.name, found.duration_s, found.random_seed) == ("Morning", 900, 42)
    assert found.status is ScenarioStatus.DRAFT
    assert (found.traffic_flows, found.restrictions) == ((), ())


@pytest.mark.parametrize(("name", "duration_s"), [(" ", 900), ("Morning", 59)])
def test_wrong_details_are_not_saved(
    service: ScenarioService, ready_id: int, name: str, duration_s: int
) -> None:
    with pytest.raises(ValueError):
        service.create_scenario(name, duration_s, 42)
    with pytest.raises(ValueError):
        service.update_scenario(ready_id, name, duration_s, 42)

    (found,) = service.list_scenarios()
    assert (found.name, found.status) == ("Morning", ScenarioStatus.READY)


def test_flows_and_restrictions_are_saved(
    service: ScenarioService, ready_id: int
) -> None:
    expected = DirectionClosure("c", 0, 60, "road work")

    assert service.add_flow(ready_id, FLOW) == FLOW
    assert service.add_restriction(ready_id, closure("c", 0, 60)) == expected
    service.remove_restriction(ready_id, 0)
    found = service.get_scenario(ready_id)
    assert found.traffic_flows == (FLOW, FLOW)
    assert found.restrictions == (expected,)


def test_wrong_flow_or_restriction_is_not_added(
    service: ScenarioService, ready_id: int
) -> None:
    with pytest.raises(ValueError, match="Unknown road segment x"):
        service.add_flow(ready_id, TrafficFlow("x", "d", 300, 0, 900))
    with pytest.raises(ValueError, match="60-901 s is not inside 0-900 s"):
        service.add_restriction(ready_id, closure("c", 60, 901))

    found = service.get_scenario(ready_id)
    assert (len(found.traffic_flows), len(found.restrictions)) == (1, 1)
    assert found.status is ScenarioStatus.READY


@pytest.mark.parametrize("change", CHANGES)
def test_changed_scenario_cannot_be_simulated(
    service: ScenarioService,
    ready_id: int,
    change: Callable[[ScenarioService, int], object],
) -> None:
    service.get_snapshot(ready_id)
    change(service, ready_id)

    assert service.get_summary(ready_id).status is ScenarioStatus.DRAFT
    with pytest.raises(ValueError, match="not READY"):
        service.get_snapshot(ready_id)


def test_scenario_with_errors_stays_draft(
    service: ScenarioService, ready_id: int
) -> None:
    service.add_restriction(ready_id, closure("c"))
    report = service.validate(ready_id)

    assert report.errors == ("Traffic flow 1: No route from a to d",)
    with pytest.raises(ValueError, match="not READY"):
        service.get_snapshot(ready_id)


def test_shorter_duration_is_reported_by_validation(
    service: ScenarioService, ready_id: int
) -> None:
    service.update_scenario(ready_id, "Morning", 300, 42)

    assert len(service.validate(ready_id).errors) == 2


def test_variant_keeps_flows_duration_and_seed(
    service: ScenarioService, ready_id: int
) -> None:
    variant = service.derive_variant(ready_id, "Closure")
    found = service.get_scenario(variant.id)

    assert found.id != ready_id
    assert (found.name, found.duration_s, found.random_seed) == ("Closure", 900, 42)
    assert found.traffic_flows == (FLOW,)
    assert found.restrictions == ()
    assert found.status is ScenarioStatus.DRAFT
    with pytest.raises(ValueError):
        service.derive_variant(ready_id, " ")


@pytest.mark.parametrize(
    "change", [*CHANGES, ScenarioService.validate, ScenarioService.archive_scenario]
)
def test_archived_scenario_can_only_be_read(
    service: ScenarioService,
    ready_id: int,
    change: Callable[[ScenarioService, int], object],
) -> None:
    service.archive_scenario(ready_id)

    with pytest.raises(ValueError, match="ARCHIVED"):
        change(service, ready_id)
    with pytest.raises(ValueError, match="not READY"):
        service.get_snapshot(ready_id)
    assert service.get_summary(ready_id).status is ScenarioStatus.ARCHIVED
    assert service.derive_variant(ready_id, "Copy").traffic_flows == (FLOW,)


@pytest.mark.parametrize(
    "use",
    [
        *CHANGES,
        ScenarioService.validate,
        ScenarioService.archive_scenario,
        ScenarioService.get_scenario,
        ScenarioService.get_snapshot,
        ScenarioService.get_summary,
        lambda service, id: service.derive_variant(id, "Copy"),
    ],
)
def test_unknown_scenario_is_rejected(
    service: ScenarioService, use: Callable[[ScenarioService, int], object]
) -> None:
    with pytest.raises(ValueError, match="Unknown scenario: 999"):
        use(service, 999)
