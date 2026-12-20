from unittest.mock import Mock

import pytest

from cityscope.business.analysis.analysis_trigger import AnalysisTrigger
from cityscope.business.simulation import (
    RunEventPublisher,
    RunInfo,
    RunStatus,
    SimulationRunListener,
)


@pytest.mark.parametrize(
    "status", [RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED]
)
def test_notify_each_listener_once_even_when_one_fails(status, caplog):
    publisher = RunEventPublisher()
    run = RunInfo("run", 1, status, "grid", 900, 42, "flows")
    broken = Mock(spec=SimulationRunListener)
    broken.on_run_finished.side_effect = RuntimeError("Listener unavailable")
    listener = Mock(spec=SimulationRunListener)
    analysis = Mock()
    publisher.subscribe(broken)
    publisher.subscribe(listener)
    publisher.subscribe(listener)
    publisher.subscribe(AnalysisTrigger(analysis))
    publisher.publish_finished(run)
    broken.on_run_finished.assert_called_once_with(run)
    listener.on_run_finished.assert_called_once_with(run)
    assert "Listener unavailable" in caplog.text
    if status is RunStatus.COMPLETED:
        analysis.analyze_run.assert_called_once_with(run.run_id)
    else:
        analysis.analyze_run.assert_not_called()


@pytest.mark.parametrize(
    "status", [RunStatus.QUEUED, RunStatus.PREPARING, RunStatus.RUNNING]
)
def test_reject_unfinished_runs(status):
    publisher = RunEventPublisher()
    listener = Mock(spec=SimulationRunListener)
    publisher.subscribe(listener)
    with pytest.raises(ValueError, match="finished"):
        publisher.publish_finished(RunInfo("run", 1, status, "grid", 900, 42, "flows"))
    listener.on_run_finished.assert_not_called()


@pytest.mark.parametrize("listener", [None, object()])
def test_subscription_requires_a_run_finished_handler(listener):
    publisher = RunEventPublisher()
    with pytest.raises(TypeError, match="on_run_finished"):
        publisher.subscribe(listener)
