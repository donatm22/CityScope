import pytest

from cityscope.business.analysis import KpiReport, ScenarioComparison
from cityscope.business.analysis.comparability import Comparability


def make_comparison(segment_deltas: dict[str, float]) -> ScenarioComparison:
    return ScenarioComparison(
        title="Normal traffic / Agim Ramadani closed",
        comparability=Comparability.FULL,
        baseline=KpiReport("run-1"),
        variant=KpiReport("run-2"),
        segment_deltas=segment_deltas,
    )


def test_unsaved_comparison_has_no_id() -> None:
    assert make_comparison({}).id is None


def test_most_affected_segments_start_with_the_slowest() -> None:
    comparison = make_comparison({"a": 2.0, "b": 9.5, "c": 4.0})

    assert comparison.most_affected_segments(2) == ["b", "c"]


def test_segments_that_did_not_slow_down_are_left_out() -> None:
    comparison = make_comparison({"faster": -3.0, "same": 0.0, "slower": 1.0})

    assert comparison.most_affected_segments(10) == ["slower"]


def test_equal_deltas_are_ordered_by_segment_id() -> None:
    comparison = make_comparison({"b": 5.0, "a": 5.0})

    assert comparison.most_affected_segments(2) == ["a", "b"]


def test_segment_limit_must_not_be_negative() -> None:
    comparison = make_comparison({"a": 1.0})

    assert comparison.most_affected_segments(0) == []
    with pytest.raises(ValueError):
        comparison.most_affected_segments(-1)
