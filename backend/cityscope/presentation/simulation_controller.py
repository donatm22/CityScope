from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, PositiveInt

from cityscope.business.simulation.playback import PlaybackFrame
from cityscope.business.simulation.run_info import RunInfo
from cityscope.business.simulation.simulation_service import (
    RunConflict,
    SimulationService,
    SimulationUnavailable,
    UnknownRun,
)
from cityscope.presentation.auth import AuthController


class StartRunRequest(BaseModel):
    scenario_id: PositiveInt


class PlaybackChunk(BaseModel):
    run_id: str
    from_s: int
    to_s: int
    frames: list[PlaybackFrame]


class SimulationController:
    def __init__(self, service: SimulationService, auth: AuthController | None) -> None:
        self._service = service
        self.router = APIRouter(
            prefix="/api/simulation",
            tags=["simulation"],
            dependencies=[Depends(auth.require_user)] if auth else [],
        )
        self.router.add_api_route(
            "/runs", self.start_run, methods=["POST"], status_code=202
        )
        self.router.add_api_route("/runs/{run_id}", self.get_run, methods=["GET"])
        self.router.add_api_route(
            "/runs/{run_id}/cancel", self.cancel_run, methods=["POST"], status_code=202
        )
        self.router.add_api_route(
            "/runs/{run_id}/playback", self.get_playback, methods=["GET"]
        )

    def start_run(self, request: StartRunRequest) -> RunInfo:
        try:
            return self._service.start_run(request.scenario_id)
        except SimulationUnavailable as error:
            raise HTTPException(503, str(error)) from error
        except ValueError as error:
            raise HTTPException(400, str(error)) from error

    def get_run(self, run_id: str) -> RunInfo:
        try:
            return self._service.get_run_info(run_id)
        except UnknownRun as error:
            raise HTTPException(404, str(error)) from error

    def cancel_run(self, run_id: str) -> RunInfo:
        try:
            return self._service.cancel_run(run_id)
        except UnknownRun as error:
            raise HTTPException(404, str(error)) from error
        except RunConflict as error:
            raise HTTPException(409, str(error)) from error

    def get_playback(
        self,
        run_id: str,
        from_s: Annotated[int, Query(ge=0)],
        to_s: Annotated[int, Query(gt=0)],
    ) -> PlaybackChunk:
        try:
            frames = self._service.get_playback(run_id, from_s, to_s)
        except UnknownRun as error:
            raise HTTPException(404, str(error)) from error
        except RunConflict as error:
            raise HTTPException(409, str(error)) from error
        except ValueError as error:
            raise HTTPException(400, str(error)) from error
        return PlaybackChunk(run_id=run_id, from_s=from_s, to_s=to_s, frames=frames)
