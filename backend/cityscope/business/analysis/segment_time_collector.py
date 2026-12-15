from cityscope.business.simulation import TripRecord


class SegmentTimeCollector:
    """Mean time spent on each road segment, in seconds.

    Not a KpiCalculator, because it returns one value per segment. Unfinished
    trips count too: vehicles stuck behind a closure show where traffic slowed.
    """

    def __init__(self) -> None:
        self._total_s: dict[str, float] = {}
        self._count: dict[str, int] = {}

    def accept(self, trip: TripRecord) -> None:
        for segment_id, seconds in trip.segment_times:
            self._total_s[segment_id] = self._total_s.get(segment_id, 0.0) + seconds
            self._count[segment_id] = self._count.get(segment_id, 0) + 1

    def result(self) -> dict[str, float]:
        return {
            segment_id: total_s / self._count[segment_id]
            for segment_id, total_s in self._total_s.items()
        }
