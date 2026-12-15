import pytest
from fakes import FakeSimulationResultsProvider

from cityscope.business.analysis import AnalysisService
from cityscope.business.analysis.analysis_trigger import AnalysisTrigger
from cityscope.business.simulation import RunInfo, RunStatus
from cityscope.data.analysis import AnalysisRepository


def finish_run(repository: AnalysisRepository, status: RunStatus) -> None:
    run = RunInfo("run-1", 1, status, "prishtina", 900, 42, "abc")
    results = FakeSimulationResultsProvider()
    results.add_run(run)
    AnalysisTrigger(AnalysisService(results, repository)).on_run_finished(run)


def test_completed_run_is_analyzed(repository: AnalysisRepository) -> None:
    finish_run(repository, RunStatus.COMPLETED)

    assert repository.find_report("run-1") is not None


@pytest.mark.parametrize("status", [RunStatus.FAILED, RunStatus.CANCELLED])
def test_other_runs_are_ignored(
    repository: AnalysisRepository, status: RunStatus
) -> None:
    finish_run(repository, status)

    assert repository.find_report("run-1") is None
