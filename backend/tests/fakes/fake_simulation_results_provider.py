from collections.abc import Iterable, Iterator

from cityscope.business.simulation import RunInfo, RunStatus, TripRecord


class FakeSimulationResultsProvider:
    """SimulationResultsProvider that serves runs added by the test."""

    def __init__(self) -> None:
        self._runs: dict[str, tuple[RunInfo, tuple[TripRecord, ...]]] = {}

    def add_run(self, run: RunInfo, trips: Iterable[TripRecord] = ()) -> None:
        self._runs[run.run_id] = (run, tuple(trips))

    def get_run_info(self, run_id: str) -> RunInfo:
        run, _ = self._find(run_id)
        return run

    def iter_trip_records(self, run_id: str) -> Iterator[TripRecord]:
        run, trips = self._find(run_id)
        if run.status is not RunStatus.COMPLETED:
            raise ValueError(f"Run {run_id} is not COMPLETED")
        return iter(trips)

    def _find(self, run_id: str) -> tuple[RunInfo, tuple[TripRecord, ...]]:
        if run_id not in self._runs:
            raise ValueError(f"Unknown run: {run_id}")
        return self._runs[run_id]
