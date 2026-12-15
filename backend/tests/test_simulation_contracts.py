from dataclasses import FrozenInstanceError

import pytest

from cityscope.business.simulation import RunInfo, RunStatus, TripRecord


def test_queued_run_preserves_comparison_inputs() -> None:
    run = RunInfo(
        run_id="run-1",
        scenario_id=1,
        status=RunStatus.QUEUED,
        network_id="prishtina",
        duration_s=900,
        random_seed=42,
        flows_hash="abc",
    )

    assert run.started_at is None
    assert run.finished_at is None
    assert run.simulated_time_s == 0
    with pytest.raises(FrozenInstanceError):
        run.random_seed = 7


def test_unfinished_trips_keep_separate_segment_times() -> None:
    first = TripRecord("v1", "CAR", 5, None, 120, 15, 3, 1, False)
    second = TripRecord("v2", "CAR", 8, None, 80, 12, 2, 0, False)

    first.segment_times.append(("edge-1", 6.5))
    assert first.arrival_s is None
    assert second.segment_times == []
