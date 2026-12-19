from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING

from .restriction import Restriction
from .restriction_factory import RestrictionFactory, RestrictionSpec
from .scenario import Scenario
from .scenario_errors import ScenarioNotFoundError
from .scenario_provider import ScenarioProvider
from .scenario_snapshot import ScenarioSnapshot
from .scenario_summary import ScenarioSummary
from .scenario_validator import ScenarioValidator
from .traffic_flow import TrafficFlow
from .validation_report import ValidationReport

if TYPE_CHECKING:
    # The repository imports Scenario, so a runtime import would be circular.
    from cityscope.data.scenarios import ScenarioRepository


class StoredScenarioProvider(ScenarioProvider):
    def __init__(self, repository: ScenarioRepository) -> None:
        self._repository = repository

    def get_scenario(self, scenario_id: int) -> Scenario:
        scenario = self._repository.find_by_id(scenario_id)
        if scenario is None:
            raise ScenarioNotFoundError(f"Unknown scenario: {scenario_id}")
        return scenario

    def get_snapshot(self, scenario_id: int) -> ScenarioSnapshot:
        return self.get_scenario(scenario_id).to_snapshot()

    def get_summary(self, scenario_id: int) -> ScenarioSummary:
        scenario = self.get_scenario(scenario_id)
        return ScenarioSummary(scenario.name, scenario.status)


class ScenarioService(StoredScenarioProvider):
    """Creates, edits, validates and archives scenarios.

    Every method that takes a ``scenario_id`` raises ``ValueError`` if the
    scenario is unknown, and methods that change it also if it is ARCHIVED.
    Changes raise ``RuntimeError`` if another request changed the same scenario
    at the same time.
    """

    def __init__(
        self, repository: ScenarioRepository, validator: ScenarioValidator
    ) -> None:
        super().__init__(repository)
        self._validator = validator
        self._factory = RestrictionFactory()

    def create_scenario(self, name: str, duration_s: int, seed: int) -> Scenario:
        """Create a DRAFT scenario without flows and restrictions.

        Raises:
            ValueError: If the name is empty or the duration is not allowed.
        """

        _require_no_errors(self._validator.check_details(name, duration_s))
        scenario = Scenario(name, duration_s, seed)
        self._repository.save(scenario)
        return scenario

    def list_scenarios(self) -> list[Scenario]:
        return self._repository.find_all()

    def update_scenario(
        self, scenario_id: int, name: str, duration_s: int, seed: int
    ) -> Scenario:
        """Change the name, duration and seed, and return to DRAFT.

        Flows and restrictions that no longer fit in a shorter duration are
        kept, and ``validate`` reports them.

        Raises:
            ValueError: If the name is empty or the duration is not allowed.
        """

        _require_no_errors(self._validator.check_details(name, duration_s))
        return self._change(
            scenario_id,
            lambda scenario: scenario.change_details(name, duration_s, seed),
        )

    def replace_design(
        self,
        scenario_id: int,
        name: str,
        duration_s: int,
        seed: int,
        flows: Iterable[TrafficFlow],
        specs: Iterable[RestrictionSpec],
    ) -> Scenario:
        """Replace everything in the scenario at once and return it to DRAFT.

        Raises:
            ValueError: If any value is not allowed. Nothing is changed then.
        """

        flows = tuple(flows)
        restrictions = tuple(self._factory.create(spec) for spec in specs)
        errors = self._validator.check_details(name, duration_s)
        for flow in flows:
            errors += self._validator.check_flow(flow, duration_s)
        for restriction in restrictions:
            errors += self._validator.check_restriction(restriction, duration_s)
        _require_no_errors(errors)

        def replace(scenario: Scenario) -> None:
            scenario.change_details(name, duration_s, seed)
            scenario.replace_content(flows, restrictions)

        return self._change(scenario_id, replace)

    def add_flow(self, scenario_id: int, flow: TrafficFlow) -> TrafficFlow:
        """Add a traffic flow and return the scenario to DRAFT.

        Raises:
            ValueError: If a segment is unknown or another value is not allowed.
        """

        def add(scenario: Scenario) -> None:
            _require_no_errors(self._validator.check_flow(flow, scenario.duration_s))
            scenario.add_flow(flow)

        self._change(scenario_id, add)
        return flow

    def remove_flow(self, scenario_id: int, index: int) -> None:
        """Remove the flow at this position, counted from 0."""

        self._change(scenario_id, lambda scenario: scenario.remove_flow(index))

    def add_restriction(self, scenario_id: int, spec: RestrictionSpec) -> Restriction:
        """Add a closure or speed reduction and return the scenario to DRAFT.

        Raises:
            ValueError: If the segment is unknown, the time is outside the
                scenario or another value is not allowed.
        """

        restriction = self._factory.create(spec)

        def add(scenario: Scenario) -> None:
            _require_no_errors(
                self._validator.check_restriction(restriction, scenario.duration_s)
            )
            scenario.add_restriction(restriction)

        self._change(scenario_id, add)
        return restriction

    def remove_restriction(self, scenario_id: int, index: int) -> None:
        """Remove the restriction at this position, counted from 0."""

        self._change(scenario_id, lambda scenario: scenario.remove_restriction(index))

    def validate(self, scenario_id: int) -> ValidationReport:
        """Make the scenario READY, or DRAFT if it has errors."""

        scenario = self.get_scenario(scenario_id)
        report = self._validator.validate(scenario)
        if report.is_valid:
            scenario.mark_ready()
        else:
            scenario.mark_draft()
        self._repository.save(scenario)
        return report

    def derive_variant(self, scenario_id: int, name: str) -> Scenario:
        """Create a DRAFT with the same flows, duration and seed.

        The seed stays the same so that the two simulations can be compared.
        Restrictions are not copied.

        Raises:
            ValueError: If the name is empty.
        """

        base = self.get_scenario(scenario_id)
        _require_no_errors(self._validator.check_details(name, base.duration_s))
        variant = Scenario(name, base.duration_s, base.random_seed, base.traffic_flows)
        self._repository.save(variant)
        return variant

    def archive_scenario(self, scenario_id: int) -> None:
        """Keep the scenario only for reading."""

        self._change(scenario_id, Scenario.archive)

    def _change(self, scenario_id: int, edit: Callable[[Scenario], None]) -> Scenario:
        scenario = self.get_scenario(scenario_id)
        edit(scenario)
        self._repository.save(scenario)
        return scenario


def _require_no_errors(errors: list[str]) -> None:
    if errors:
        raise ValueError("; ".join(errors))
