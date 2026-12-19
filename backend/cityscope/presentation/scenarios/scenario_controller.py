from collections.abc import Iterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field

from cityscope.business.scenarios import ScenarioService
from cityscope.business.scenarios.restriction_factory import (
    RestrictionFactory,
    RestrictionSpec,
)
from cityscope.business.scenarios.scenario import Scenario
from cityscope.business.scenarios.scenario_errors import (
    ScenarioArchivedError,
    ScenarioConflictError,
    ScenarioNotFoundError,
)
from cityscope.business.scenarios.scenario_status import ScenarioStatus
from cityscope.business.scenarios.traffic_flow import TrafficFlow

SQLITE_INT_MAX = 2**63 - 1
ScenarioId = Annotated[int, Path(ge=1, le=SQLITE_INT_MAX)]


class ScenarioDetails(BaseModel):
    name: str
    duration_s: int
    seed: int = Field(ge=-(2**63), le=SQLITE_INT_MAX)


class ScenarioDesign(ScenarioDetails):
    traffic_flows: tuple[TrafficFlow, ...]
    restrictions: tuple[RestrictionSpec, ...]


class ScenarioResponse(ScenarioDesign):
    id: int
    status: ScenarioStatus


class VariantRequest(BaseModel):
    name: str


class ValidationResponse(BaseModel):
    is_valid: bool
    errors: tuple[str, ...]


class ScenarioController:
    """REST endpoints for designing traffic scenarios."""

    def __init__(self, service: ScenarioService) -> None:
        self._service = service
        self._factory = RestrictionFactory()
        self.router = APIRouter(prefix="/api/scenarios", tags=["scenarios"])
        self.router.add_api_route("", self.list_scenarios, methods=["GET"])
        self.router.add_api_route(
            "", self.create_scenario, methods=["POST"], status_code=201
        )
        self.router.add_api_route("/{scenario_id}", self.get_scenario, methods=["GET"])
        self.router.add_api_route("/{scenario_id}", self.update_scenario, methods=["PUT"])
        self.router.add_api_route(
            "/{scenario_id}/design", self.replace_design, methods=["PUT"]
        )
        self.router.add_api_route(
            "/{scenario_id}/flows", self.add_flow, methods=["POST"], status_code=201
        )
        self.router.add_api_route(
            "/{scenario_id}/flows/{index}",
            self.remove_flow,
            methods=["DELETE"],
            status_code=204,
        )
        self.router.add_api_route(
            "/{scenario_id}/restrictions",
            self.add_restriction,
            methods=["POST"],
            status_code=201,
        )
        self.router.add_api_route(
            "/{scenario_id}/restrictions/{index}",
            self.remove_restriction,
            methods=["DELETE"],
            status_code=204,
        )
        self.router.add_api_route(
            "/{scenario_id}/validate", self.validate, methods=["POST"]
        )
        self.router.add_api_route(
            "/{scenario_id}/variants", self.derive_variant, methods=["POST"],
            status_code=201,
        )
        self.router.add_api_route(
            "/{scenario_id}/archive", self.archive_scenario, methods=["POST"],
            status_code=204,
        )

    def list_scenarios(self) -> list[ScenarioResponse]:
        return [self._to_response(item) for item in self._service.list_scenarios()]

    def create_scenario(self, request: ScenarioDetails) -> ScenarioResponse:
        with _handle_scenario_errors():
            scenario = self._service.create_scenario(
                request.name, request.duration_s, request.seed
            )
        return self._to_response(scenario)

    def get_scenario(self, scenario_id: ScenarioId) -> ScenarioResponse:
        with _handle_scenario_errors():
            scenario = self._service.get_scenario(scenario_id)
        return self._to_response(scenario)

    def update_scenario(
        self, scenario_id: ScenarioId, request: ScenarioDetails
    ) -> ScenarioResponse:
        with _handle_scenario_errors():
            scenario = self._service.update_scenario(
                scenario_id, request.name, request.duration_s, request.seed
            )
        return self._to_response(scenario)

    def replace_design(
        self, scenario_id: ScenarioId, request: ScenarioDesign
    ) -> ScenarioResponse:
        with _handle_scenario_errors():
            scenario = self._service.replace_design(
                scenario_id,
                request.name,
                request.duration_s,
                request.seed,
                request.traffic_flows,
                request.restrictions,
            )
        return self._to_response(scenario)

    def add_flow(self, scenario_id: ScenarioId, flow: TrafficFlow) -> TrafficFlow:
        with _handle_scenario_errors():
            return self._service.add_flow(scenario_id, flow)

    def remove_flow(self, scenario_id: ScenarioId, index: int) -> None:
        with _handle_scenario_errors():
            self._service.remove_flow(scenario_id, index)

    def add_restriction(
        self, scenario_id: ScenarioId, spec: RestrictionSpec
    ) -> RestrictionSpec:
        with _handle_scenario_errors():
            restriction = self._service.add_restriction(scenario_id, spec)
        return self._factory.to_spec(restriction)

    def remove_restriction(self, scenario_id: ScenarioId, index: int) -> None:
        with _handle_scenario_errors():
            self._service.remove_restriction(scenario_id, index)

    def validate(self, scenario_id: ScenarioId) -> ValidationResponse:
        with _handle_scenario_errors():
            report = self._service.validate(scenario_id)
        return ValidationResponse(is_valid=report.is_valid, errors=report.errors)

    def derive_variant(
        self, scenario_id: ScenarioId, request: VariantRequest
    ) -> ScenarioResponse:
        with _handle_scenario_errors():
            scenario = self._service.derive_variant(scenario_id, request.name)
        return self._to_response(scenario)

    def archive_scenario(self, scenario_id: ScenarioId) -> None:
        with _handle_scenario_errors():
            self._service.archive_scenario(scenario_id)

    def _to_response(self, scenario: Scenario) -> ScenarioResponse:
        return ScenarioResponse(
            id=scenario.id,
            name=scenario.name,
            duration_s=scenario.duration_s,
            seed=scenario.random_seed,
            status=scenario.status,
            traffic_flows=scenario.traffic_flows,
            restrictions=tuple(
                self._factory.to_spec(item) for item in scenario.restrictions
            ),
        )


@contextmanager
def _handle_scenario_errors() -> Iterator[None]:
    try:
        yield
    except ScenarioNotFoundError as error:
        raise HTTPException(404, str(error)) from error
    except (ScenarioArchivedError, ScenarioConflictError) as error:
        raise HTTPException(409, str(error)) from error
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
