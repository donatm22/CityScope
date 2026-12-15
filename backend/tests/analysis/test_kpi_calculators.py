import pytest

from cityscope.business.analysis.average_speed_calculator import AverageSpeedCalculator
from cityscope.business.analysis.average_travel_time_calculator import (
    AverageTravelTimeCalculator,
)
from cityscope.business.analysis.kpi_calculator import KpiCalculator
from cityscope.business.simulation import TripRecord


def make_trip(length_m: float, time_s: float, finished: bool = True) -> TripRecord:
    arrival_s = time_s if finished else None
    return TripRecord("v", "CAR", 0, arrival_s, length_m, time_s, 0, 0, finished)


TRIPS = [
    make_trip(1000, 100),
    make_trip(500, 200),
    make_trip(9000, 10, finished=False),
]


class FinishedTripsCalculator:
    """A KPI that exists only in this test, to check QS-C3."""

    def __init__(self) -> None:
        self._count = 0

    def name(self) -> str:
        return "finished_trips"

    def accept(self, trip: TripRecord) -> None:
        self._count += trip.finished

    def result(self) -> float:
        return float(self._count)


def calculate(
    calculators: list[KpiCalculator], trips: list[TripRecord]
) -> dict[str, float]:
    for trip in trips:
        for calculator in calculators:
            calculator.accept(trip)
    return {calculator.name(): calculator.result() for calculator in calculators}


def test_average_speed_is_total_distance_over_total_time() -> None:
    # 1500 m in 300 s = 18 km/h. The mean of the two speeds would be 22.5.
    values = calculate([AverageSpeedCalculator()], TRIPS)

    assert values == {"average_speed_kmh": pytest.approx(18.0)}


def test_average_travel_time_uses_finished_trips() -> None:
    values = calculate([AverageTravelTimeCalculator()], TRIPS)

    assert values == {"average_travel_time_s": pytest.approx(150.0)}


@pytest.mark.parametrize("trips", [[], [make_trip(300, 40, finished=False)]])
def test_result_is_zero_without_finished_trips(trips: list[TripRecord]) -> None:
    values = calculate([AverageSpeedCalculator(), AverageTravelTimeCalculator()], trips)

    assert values == {"average_speed_kmh": 0.0, "average_travel_time_s": 0.0}


def test_new_kpi_needs_only_a_new_class() -> None:
    values = calculate(
        [
            AverageSpeedCalculator(),
            AverageTravelTimeCalculator(),
            FinishedTripsCalculator(),
        ],
        TRIPS,
    )

    assert values == {
        "average_speed_kmh": pytest.approx(18.0),
        "average_travel_time_s": pytest.approx(150.0),
        "finished_trips": 2.0,
    }
