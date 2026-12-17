from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from cityscope.business.analysis import (
    AnalysisService,
    ComparisonService,
    KpiReport,
    ScenarioComparison,
)
from cityscope.business.analysis.analyzed_run import AnalyzedRun

MOST_AFFECTED_LIMIT = 10


class ComparisonRequest(BaseModel):
    baseline_id: str
    variant_id: str


class AnalysisController:
    """REST endpoints for KPI reports and comparisons."""

    def __init__(
        self, analysis: AnalysisService, comparisons: ComparisonService
    ) -> None:
        self._analysis = analysis
        self._comparisons = comparisons
        self.router = APIRouter(prefix="/api/analysis", tags=["analysis"])
        self.router.add_api_route("/runs", self.list_runs, methods=["GET"])
        self.router.add_api_route("/runs/{run_id}", self.get_analysis, methods=["GET"])
        self.router.add_api_route(
            "/comparisons", self.create_comparison, methods=["POST"], status_code=201
        )
        self.router.add_api_route(
            "/comparisons/{comparison_id}/export", self.export, methods=["GET"]
        )

    def list_runs(self) -> list[dict[str, Any]]:
        """Return the runs that have a report, the newest first."""

        return [_analyzed_run_to_dict(item) for item in self._comparisons.list_runs()]

    def get_analysis(self, run_id: str) -> dict[str, Any]:
        """Return the report: 404 for an unknown run, 409 if it is not ready."""

        try:
            report = self._analysis.get_analysis(run_id)
        except ValueError as error:
            raise HTTPException(404, str(error)) from error
        if report is None:
            raise HTTPException(409, f"Run {run_id} has no AVAILABLE report")
        return _report_to_dict(report)

    def create_comparison(self, request: ComparisonRequest) -> dict[str, Any]:
        """Compare two runs: 400 if they cannot be compared."""

        try:
            comparison = self._comparisons.compare(
                request.baseline_id, request.variant_id
            )
        except ValueError as error:
            raise HTTPException(400, str(error)) from error
        return _comparison_to_dict(comparison)

    def export(self, comparison_id: int, format: Literal["csv"] = "csv") -> Response:
        """Download a comparison: 404 if it is unknown."""

        try:
            content = self._comparisons.export(comparison_id, format)
        except ValueError as error:
            raise HTTPException(404, str(error)) from error
        filename = f"comparison-{comparison_id}.{format}"
        return Response(
            content,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )


def _analyzed_run_to_dict(item: AnalyzedRun) -> dict[str, Any]:
    finished_at = item.run.finished_at
    return {
        "run_id": item.run.run_id,
        "scenario_id": item.run.scenario_id,
        "scenario_name": item.scenario_name,
        "duration_s": item.run.duration_s,
        "finished_at": finished_at.isoformat() if finished_at else None,
        "status": item.status.value,
    }


def _report_to_dict(report: KpiReport) -> dict[str, Any]:
    return {
        "run_id": report.run_id,
        "status": report.status.value,
        "values": report.values,
        "segment_times": report.segment_times,
        "created_at": report.created_at.isoformat(),
    }


def _comparison_to_dict(comparison: ScenarioComparison) -> dict[str, Any]:
    return {
        "id": comparison.id,
        "title": comparison.title,
        "comparability": comparison.comparability.value,
        "baseline": _report_to_dict(comparison.baseline),
        "variant": _report_to_dict(comparison.variant),
        "deltas": comparison.deltas,
        "percent_changes": {
            kpi: comparison.percent_change(kpi) for kpi in comparison.deltas
        },
        "segment_deltas": comparison.segment_deltas,
        "most_affected_segments": comparison.most_affected_segments(
            MOST_AFFECTED_LIMIT
        ),
    }
