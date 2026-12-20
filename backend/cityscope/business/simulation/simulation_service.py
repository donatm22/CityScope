from collections.abc import Iterator
from dataclasses import replace
from hashlib import file_digest
from pathlib import Path
from typing import TYPE_CHECKING

from cityscope.business.scenarios import ScenarioProvider

from .playback import PlaybackFrame, read_playback
from .route_times import read_route_times
from .run_executor import RunExecutor
from .run_info import RunInfo
from .run_status import CANCELLABLE_STATUSES, RunStatus
from .simulation_run import SimulationRun
from .trip_reader import iter_trips
from .trip_record import TripRecord

if TYPE_CHECKING:
    from cityscope.data.simulation import RunRepository


class UnknownRun(ValueError):
    pass


class SimulationUnavailable(RuntimeError):
    pass


class RunConflict(ValueError):
    pass


class SimulationService:
    def __init__(
        self,
        repository: "RunRepository",
        runs_dir: Path,
        *,
        scenarios: ScenarioProvider | None = None,
        executor: RunExecutor | None = None,
        network_file: Path | None = None,
    ) -> None:
        self._repository = repository
        self._runs_dir = runs_dir.resolve()
        self._scenarios = scenarios
        self._executor = executor
        self._network_file = network_file

    def start_run(self, scenario_id: int) -> RunInfo:
        if (
            self._scenarios is None
            or self._executor is None
            or self._network_file is None
        ):
            raise SimulationUnavailable(
                "A SUMO network is required to start simulations"
            )
        snapshot = self._scenarios.get_snapshot(scenario_id)
        try:
            with self._network_file.open("rb") as source:
                network_id = file_digest(source, "sha256").hexdigest()
        except OSError as error:
            raise SimulationUnavailable(
                "The SUMO network file is unavailable"
            ) from error
        run = SimulationRun(snapshot, network_id)
        queued = run.to_run_info()
        self._executor.execute(run)
        return queued

    def cancel_run(self, run_id: str) -> RunInfo:
        info = self.get_run_info(run_id)
        if info.status not in CANCELLABLE_STATUSES:
            raise RunConflict(f"Run {run_id} cannot be cancelled")
        if self._executor is None or not self._executor.cancel(run_id):
            raise RunConflict(f"Run {run_id} is no longer cancellable")
        return self.get_run_info(run_id)

    def get_run_info(self, run_id: str) -> RunInfo:
        run = self._repository.find_by_id(run_id)
        if run is None:
            raise UnknownRun(f"Unknown run {run_id}")
        return run.to_run_info()

    def iter_trip_records(self, run_id: str) -> Iterator[TripRecord]:
        info = self.get_run_info(run_id)
        if info.status != RunStatus.COMPLETED:
            raise ValueError(f"Run {run_id} is not COMPLETED")
        output = self._output_dir(info.run_id)
        times = read_route_times(output / "routes.xml", info.duration_s)
        for trip in iter_trips(output / "tripinfo.xml"):
            if trip.vehicle_id not in times:
                raise ValueError(f"Missing route measurements for vehicle {trip.vehicle_id}")
            yield replace(trip, segment_times=times.pop(trip.vehicle_id))

    def get_playback(self, run_id: str, from_s: int, to_s: int) -> list[PlaybackFrame]:
        info = self.get_run_info(run_id)
        if info.status != RunStatus.COMPLETED:
            raise RunConflict(f"Run {run_id} is not COMPLETED")
        if not 0 <= from_s < to_s <= info.duration_s:
            raise ValueError(f"Expected 0 <= from_s < to_s <= {info.duration_s}")
        try:
            return read_playback(
                self._output_dir(info.run_id) / "positions.xml", from_s, to_s
            )
        except FileNotFoundError as error:
            raise RunConflict(f"Playback is unavailable for run {run_id}") from error

    def _output_dir(self, run_id: str) -> Path:
        output = (self._runs_dir / run_id / "output").resolve()
        if not output.is_relative_to(self._runs_dir):
            raise ValueError("Invalid run directory")
        return output
