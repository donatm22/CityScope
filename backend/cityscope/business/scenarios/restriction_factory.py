from dataclasses import asdict, dataclass, fields
from enum import Enum

from .restriction import DirectionClosure, Restriction, SpeedReduction


class RestrictionType(Enum):
    DIRECTION_CLOSURE = "DIRECTION_CLOSURE"
    SPEED_REDUCTION = "SPEED_REDUCTION"


@dataclass(frozen=True)
class RestrictionSpec:
    """The data for a new restriction.

    Fields that the chosen type does not use are ignored.
    """

    type: RestrictionType
    segment_id: str
    start_s: int
    end_s: int
    reason: str = ""
    exempt_classes: tuple[str, ...] = ()
    new_speed_limit_kmh: float | None = None


# Register a new restriction type here.
_CLASSES: dict[RestrictionType, type[Restriction]] = {
    RestrictionType.DIRECTION_CLOSURE: DirectionClosure,
    RestrictionType.SPEED_REDUCTION: SpeedReduction,
}


class RestrictionFactory:
    """Converts between restrictions and their specs."""

    def create(self, spec: RestrictionSpec) -> Restriction:
        """Create the restriction class registered for the type.

        Raises:
            ValueError: If the type is unknown or one of its values is missing.
        """

        restriction_class = _CLASSES.get(spec.type)
        if restriction_class is None:
            raise ValueError(f"Unknown restriction type: {spec.type}")
        values = {
            field.name: getattr(spec, field.name) for field in fields(restriction_class)
        }
        for name, value in values.items():
            if value is None:
                raise ValueError(f"{spec.type.value} needs {name}")
        return restriction_class(**values)

    def to_spec(self, restriction: Restriction) -> RestrictionSpec:
        """Return the spec that creates an equal restriction."""

        for restriction_type, restriction_class in _CLASSES.items():
            if type(restriction) is restriction_class:
                return RestrictionSpec(type=restriction_type, **asdict(restriction))
        raise ValueError(f"Unknown restriction: {type(restriction).__name__}")
