import pytest

from cityscope.business.scenarios.restriction import (
    DirectionClosure,
    Restriction,
    SpeedReduction,
)
from cityscope.business.scenarios.restriction_factory import (
    RestrictionFactory,
    RestrictionSpec,
    RestrictionType,
)

CLOSURE = DirectionClosure("a", 60, 540, "road work", ("BUS",))
REDUCTION = SpeedReduction("a", 60, 540, "school", 30.0)


def test_creates_a_direction_closure() -> None:
    spec = RestrictionSpec(
        RestrictionType.DIRECTION_CLOSURE, "a", 60, 540, "road work", ("BUS",)
    )

    assert RestrictionFactory().create(spec) == CLOSURE


def test_creates_a_speed_reduction() -> None:
    spec = RestrictionSpec(
        RestrictionType.SPEED_REDUCTION,
        "a",
        60,
        540,
        "school",
        new_speed_limit_kmh=30.0,
    )

    assert RestrictionFactory().create(spec) == REDUCTION


def test_speed_reduction_needs_a_limit() -> None:
    spec = RestrictionSpec(RestrictionType.SPEED_REDUCTION, "a", 60, 540)

    with pytest.raises(ValueError, match="new_speed_limit_kmh"):
        RestrictionFactory().create(spec)


def test_unknown_type_is_rejected() -> None:
    spec = RestrictionSpec("LANE_CLOSURE", "a", 60, 540)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="LANE_CLOSURE"):
        RestrictionFactory().create(spec)


@pytest.mark.parametrize("restriction", [CLOSURE, REDUCTION])
def test_spec_creates_an_equal_restriction(restriction: Restriction) -> None:
    factory = RestrictionFactory()

    assert factory.create(factory.to_spec(restriction)) == restriction


def test_restriction_is_active_from_its_start_until_its_end() -> None:
    times = [59, 60, 539, 540]

    assert [CLOSURE.is_active_at(time) for time in times] == [False, True, True, False]
