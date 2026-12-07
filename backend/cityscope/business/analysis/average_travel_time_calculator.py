from cityscope.business.simulation import TripRecord


class AverageTravelTimeCalculator:
    """Mean travel time of the finished trips, in seconds."""

    def __init__(self) -> None:
        self._sum_s = 0.0
        self._count = 0

    def name(self) -> str:
        return "average_travel_time_s"

    def accept(self, trip: TripRecord) -> None:
        if trip.finished:
            self._sum_s += trip.travel_time_s
            self._count += 1

    def result(self) -> float:
        if self._count == 0:
            return 0.0
        return self._sum_s / self._count
