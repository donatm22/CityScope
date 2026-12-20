from collections.abc import Iterator
from typing import Protocol

from .run_info import RunInfo
from .trip_record import TripRecord


class SimulationResultsProvider(Protocol):
    def get_run_info(self, run_id: str) -> RunInfo: ...

    def iter_trip_records(self, run_id: str) -> Iterator[TripRecord]:
        """Yield trips with ordered (SUMO edge ID, observed seconds) visits."""
        ...
