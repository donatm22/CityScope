import pytest

from cityscope.business.analysis.segment_time_collector import SegmentTimeCollector
from cityscope.business.simulation import TripRecord


def make_trip(
    segment_times: list[tuple[str, float]], finished: bool = True
) -> TripRecord:
    arrival_s = 60 if finished else None
    return TripRecord("v", "CAR", 0, arrival_s, 500, 60, 0, 0, finished, segment_times)


def test_time_is_averaged_for_each_segment() -> None:
    collector = SegmentTimeCollector()
    collector.accept(make_trip([("a", 10.0), ("b", 4.0)]))
    collector.accept(make_trip([("a", 20.0)]))

    assert collector.result() == {"a": pytest.approx(15.0), "b": pytest.approx(4.0)}


def test_each_pass_over_a_segment_counts() -> None:
    collector = SegmentTimeCollector()
    collector.accept(make_trip([("a", 10.0), ("b", 4.0), ("a", 30.0)]))

    assert collector.result()["a"] == pytest.approx(20.0)


def test_unfinished_trips_are_included() -> None:
    collector = SegmentTimeCollector()
    collector.accept(make_trip([("a", 10.0)]))
    collector.accept(make_trip([("a", 50.0)], finished=False))

    assert collector.result() == {"a": pytest.approx(30.0)}


def test_result_is_empty_without_trips() -> None:
    assert SegmentTimeCollector().result() == {}
