from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from cityscope.business.simulation import RunStatus, SimulationResultsProvider

from .analysis_status import AnalysisStatus
from .average_speed_calculator import AverageSpeedCalculator
from .average_travel_time_calculator import AverageTravelTimeCalculator
from .kpi_calculator import KpiCalculator
from .kpi_report import KpiReport
from .segment_time_collector import SegmentTimeCollector

if TYPE_CHECKING:
    # The repository imports KpiReport, so a runtime import would be circular.
    from cityscope.data.analysis import AnalysisRepository

# To add a KPI, write its calculator class and add it here.
CALCULATORS: tuple[Callable[[], KpiCalculator], ...] = (
    AverageSpeedCalculator,
    AverageTravelTimeCalculator,
)


class AnalysisService:
    """Computes, stores and returns the KPI report of a simulation run."""

    def __init__(
        self, results: SimulationResultsProvider, repository: AnalysisRepository
    ) -> None:
        self._results = results
        self._repository = repository

    def analyze_run(self, run_id: str) -> KpiReport:
        """Compute and save the report of a COMPLETED run.

        A report that is already AVAILABLE is returned as it is. If the
        analysis fails, the report is saved as FAILED and the error is raised
        again; calling this method again retries it.

        Raises:
            ValueError: If the run is unknown or is not COMPLETED.
        """

        if self._results.get_run_info(run_id).status is not RunStatus.COMPLETED:
            raise ValueError(f"Run {run_id} is not COMPLETED")
        existing = self._repository.find_report(run_id)
        if existing is not None and existing.status is AnalysisStatus.AVAILABLE:
            return existing

        self._repository.save_report(KpiReport(run_id, AnalysisStatus.COMPUTING))
        try:
            report = self._compute(run_id)
            self._repository.save_report(report)
        except Exception:
            self._repository.save_report(KpiReport(run_id, AnalysisStatus.FAILED))
            raise
        return report

    def get_analysis(self, run_id: str) -> KpiReport | None:
        """Return the report of a run, or None while it is not AVAILABLE.

        Raises:
            ValueError: If the run is unknown.
        """

        self._results.get_run_info(run_id)
        report = self._repository.find_report(run_id)
        if report is None or report.status is not AnalysisStatus.AVAILABLE:
            return None
        return report

    def _compute(self, run_id: str) -> KpiReport:
        calculators = [create() for create in CALCULATORS]
        collector = SegmentTimeCollector()
        for trip in self._results.iter_trip_records(run_id):
            for calculator in calculators:
                calculator.accept(trip)
            collector.accept(trip)
        return KpiReport(
            run_id=run_id,
            status=AnalysisStatus.AVAILABLE,
            values={calculator.name(): calculator.result() for calculator in calculators},
            segment_times=collector.result(),
        )
