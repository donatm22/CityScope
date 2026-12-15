from collections.abc import Iterator

import pytest
from fakes import FakeSimulationResultsProvider

from cityscope.business.analysis import AnalysisService
from cityscope.business.analysis.analysis_status import AnalysisStatus
from cityscope.business.simulation import RunInfo, RunStatus, TripRecord
from cityscope.data.analysis import AnalysisRepository

TRIPS = [
    TripRecord("v1", "CAR", 0, 100, 1000, 100, 0, 0, True, [("a", 40.0), ("b", 60.0)]),
    TripRecord("v2", "CAR", 0, 200, 500, 200, 0, 0, True, [("a", 20.0)]),
]


class BrokenResultsProvider(FakeSimulationResultsProvider):
    """Fails while the trips are being read, until it is repaired."""

    broken = True

    def iter_trip_records(self, run_id: str) -> Iterator[TripRecord]:
        trips = super().iter_trip_records(run_id)
        yield next(trips)
        if self.broken:
            raise OSError("trip file is damaged")
        yield from trips


def make_run(run_id: str, status: RunStatus = RunStatus.COMPLETED) -> RunInfo:
    return RunInfo(run_id, 1, status, "prishtina", 900, 42, "abc")


def test_report_has_every_kpi_and_segment_time(repository: AnalysisRepository) -> None:
    results = FakeSimulationResultsProvider()
    results.add_run(make_run("run-1"), TRIPS)
    service = AnalysisService(results, repository)

    report = service.analyze_run("run-1")

    assert report.status is AnalysisStatus.AVAILABLE
    assert report.values == {
        "average_speed_kmh": pytest.approx(18.0),
        "average_travel_time_s": pytest.approx(150.0),
    }
    assert report.segment_times == {"a": pytest.approx(30.0), "b": pytest.approx(60.0)}
    assert service.get_analysis("run-1") == report


def test_same_trips_give_the_same_kpis(repository: AnalysisRepository) -> None:
    """QS-C1."""

    results = FakeSimulationResultsProvider()
    results.add_run(make_run("run-1"), TRIPS)
    results.add_run(make_run("run-2"), TRIPS)
    service = AnalysisService(results, repository)

    first, second = service.analyze_run("run-1"), service.analyze_run("run-2")

    assert first.values == second.values
    assert first.segment_times == second.segment_times


def test_available_report_is_not_computed_again(repository: AnalysisRepository) -> None:
    results = FakeSimulationResultsProvider()
    results.add_run(make_run("run-1"), TRIPS)
    service = AnalysisService(results, repository)

    assert service.analyze_run("run-1") == service.analyze_run("run-1")


def test_failed_analysis_is_saved_and_can_be_retried(
    repository: AnalysisRepository,
) -> None:
    results = BrokenResultsProvider()
    results.add_run(make_run("run-1"), TRIPS)
    service = AnalysisService(results, repository)

    with pytest.raises(OSError):
        service.analyze_run("run-1")
    failed = repository.find_report("run-1")
    assert failed is not None
    assert failed.status is AnalysisStatus.FAILED
    assert service.get_analysis("run-1") is None

    results.broken = False
    assert service.analyze_run("run-1").status is AnalysisStatus.AVAILABLE


def test_only_completed_runs_are_analyzed(repository: AnalysisRepository) -> None:
    results = FakeSimulationResultsProvider()
    results.add_run(make_run("run-1", RunStatus.RUNNING))
    service = AnalysisService(results, repository)

    with pytest.raises(ValueError):
        service.analyze_run("run-1")
    assert repository.find_report("run-1") is None
    assert service.get_analysis("run-1") is None


def test_unknown_run_is_rejected(repository: AnalysisRepository) -> None:
    service = AnalysisService(FakeSimulationResultsProvider(), repository)

    with pytest.raises(ValueError):
        service.analyze_run("run-1")
    with pytest.raises(ValueError):
        service.get_analysis("run-1")
