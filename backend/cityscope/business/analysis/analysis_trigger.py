from cityscope.business.simulation import RunInfo, RunStatus

from .analysis_service import AnalysisService


class AnalysisTrigger:
    """SimulationRunListener that analyzes every run that completes."""

    def __init__(self, service: AnalysisService) -> None:
        self._service = service

    def on_run_finished(self, run: RunInfo) -> None:
        if run.status is RunStatus.COMPLETED:
            self._service.analyze_run(run.run_id)
