from cityscope.business.simulation import TripRecord

MPS_TO_KMH = 3.6


class AverageSpeedCalculator:
    """Total distance over total time of the finished trips, in km/h."""

    def __init__(self) -> None:
        self._total_distance_m = 0.0
        self._total_time_s = 0.0

    def name(self) -> str:
        return "average_speed_kmh"

    def accept(self, trip: TripRecord) -> None:
        if trip.finished:
            self._total_distance_m += trip.route_length_m
            self._total_time_s += trip.travel_time_s

    def result(self) -> float:
        if self._total_time_s == 0:
            return 0.0
        return MPS_TO_KMH * self._total_distance_m / self._total_time_s
