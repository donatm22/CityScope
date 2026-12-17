from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING

from cityscope.business.scenarios import ScenarioProvider
from cityscope.business.simulation import RunInfo, SimulationResultsProvider

from .analysis_service import AnalysisService
from .analyzed_run import AnalyzedRun
from .comparability import Comparability
from .kpi_report import KpiReport
from .scenario_comparison import ScenarioComparison

if TYPE_CHECKING:
    # The repository imports KpiReport, so a runtime import would be circular.
    from cityscope.data.analysis import AnalysisRepository


class ComparisonService:
    """Compares two analyzed runs and exports saved comparisons."""

    def __init__(
        self,
        analysis: AnalysisService,
        results: SimulationResultsProvider,
        scenarios: ScenarioProvider,
        repository: AnalysisRepository,
    ) -> None:
        self._analysis = analysis
        self._results = results
        self._scenarios = scenarios
        self._repository = repository

    def list_runs(self) -> list[AnalyzedRun]:
        """Return the runs that have a report, the newest first."""

        runs = []
        for run_id, status in self._repository.list_statuses():
            run = self._results.get_run_info(run_id)
            name = self._scenarios.get_summary(run.scenario_id).name
            runs.append(AnalyzedRun(run, name, status))
        return runs

    def compare(self, baseline_id: str, variant_id: str) -> ScenarioComparison:
        """Compare a variant run with a baseline run and save the result.

        Raises:
            ValueError: If a run is unknown or has no AVAILABLE report, or if
                the runs use a different network or duration.
        """

        baseline_run = self._results.get_run_info(baseline_id)
        variant_run = self._results.get_run_info(variant_id)
        comparability = _check_comparability(baseline_run, variant_run)
        if comparability is Comparability.NOT_COMPARABLE:
            raise ValueError(
                f"Runs {baseline_id} and {variant_id} use a different "
                "network or duration"
            )

        baseline = self._available_report(baseline_id)
        variant = self._available_report(variant_id)
        return self._repository.save_comparison(
            ScenarioComparison(
                title=self._title(baseline_run, variant_run),
                comparability=comparability,
                baseline=baseline,
                variant=variant,
                deltas=_deltas(baseline.values, variant.values),
                segment_deltas=_deltas(baseline.segment_times, variant.segment_times),
            )
        )

    def export(self, comparison_id: int, format: str) -> bytes:
        """Return a saved comparison as a file with one row for each KPI.

        Raises:
            ValueError: If the comparison is unknown or the format is not "csv".
        """

        if format != "csv":
            raise ValueError(f"Unsupported export format: {format}")
        comparison = self._repository.find_comparison(comparison_id)
        if comparison is None:
            raise ValueError(f"Unknown comparison: {comparison_id}")

        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(["kpi", "baseline", "variant", "delta", "delta_percent"])
        for kpi, delta in comparison.deltas.items():
            writer.writerow(
                [
                    kpi,
                    comparison.baseline.values[kpi],
                    comparison.variant.values[kpi],
                    delta,
                    comparison.percent_change(kpi),
                ]
            )
        return output.getvalue().encode("utf-8")

    def _available_report(self, run_id: str) -> KpiReport:
        report = self._analysis.get_analysis(run_id)
        if report is None:
            raise ValueError(f"Run {run_id} has no AVAILABLE report")
        return report

    def _title(self, baseline: RunInfo, variant: RunInfo) -> str:
        baseline_name = self._scenarios.get_summary(baseline.scenario_id).name
        variant_name = self._scenarios.get_summary(variant.scenario_id).name
        return f"{baseline_name} / {variant_name}"


def _check_comparability(baseline: RunInfo, variant: RunInfo) -> Comparability:
    if (baseline.network_id, baseline.duration_s) != (
        variant.network_id,
        variant.duration_s,
    ):
        return Comparability.NOT_COMPARABLE
    if (baseline.random_seed, baseline.flows_hash) != (
        variant.random_seed,
        variant.flows_hash,
    ):
        return Comparability.WITH_WARNINGS
    return Comparability.FULL


def _deltas(baseline: dict[str, float], variant: dict[str, float]) -> dict[str, float]:
    """Return ``variant - baseline`` for the keys that are in both."""

    return {key: variant[key] - baseline[key] for key in baseline if key in variant}
