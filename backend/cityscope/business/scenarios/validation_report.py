from dataclasses import dataclass


@dataclass(frozen=True)
class ValidationReport:
    """The errors found in a scenario. No errors means it can be simulated."""

    errors: tuple[str, ...] = ()

    @property
    def is_valid(self) -> bool:
        return not self.errors
