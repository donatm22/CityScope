from dataclasses import dataclass

from cityscope.business.simulation import RunInfo

from .analysis_status import AnalysisStatus


@dataclass(frozen=True)
class AnalyzedRun:
    """A run that the user can choose on the results page."""

    run: RunInfo
    scenario_name: str
    status: AnalysisStatus
