from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from .route_times import read_route_times
from .run_info import RunInfo
from .run_status import RunStatus
from .trip_reader import iter_trips
from .trip_record import TripRecord

if TYPE_CHECKING:
    from cityscope.data.simulation import RunRepository


class SimulationService:
    def __init__(self, repository: "RunRepository", runs_dir: Path) -> None:
        self._repository = repository
        self._runs_dir = runs_dir.resolve()

    def get_run_info(self, run_id: str) -> RunInfo:
        run = self._repository.find_by_id(run_id)
        if run is None:
            raise ValueError(f"Unknown run {run_id}")
        return run.to_run_info()

    def iter_trip_records(self, run_id: str) -> Iterator[TripRecord]:
        info = self.get_run_info(run_id)
        if info.status != RunStatus.COMPLETED:
            raise ValueError(f"Run {run_id} is not COMPLETED")
        output = (self._runs_dir / info.run_id / "output").resolve()
        if not output.is_relative_to(self._runs_dir):
            raise ValueError("Invalid run directory")
        times = read_route_times(output / "routes.xml", info.duration_s)
        for trip in iter_trips(output / "tripinfo.xml"):
            yield replace(trip, segment_times=times.pop(trip.vehicle_id))
