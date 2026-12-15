from typing import Protocol

from cityscope.business.simulation import TripRecord


class KpiCalculator(Protocol):
    """Computes one KPI from the trips of a run, read one at a time.

    A calculator keeps running totals, so each run needs a new object.
    """

    def name(self) -> str: ...

    def accept(self, trip: TripRecord) -> None: ...

    def result(self) -> float: ...
