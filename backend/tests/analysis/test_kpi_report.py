from dataclasses import FrozenInstanceError

import pytest

from cityscope.business.analysis import KpiReport
from cityscope.business.analysis.analysis_status import AnalysisStatus


def test_new_report_is_pending_and_empty() -> None:
    report = KpiReport("run-1")

    assert report.status is AnalysisStatus.PENDING
    assert report.values == {}
    assert report.segment_times == {}
    assert report.created_at.tzinfo is not None
    with pytest.raises(FrozenInstanceError):
        report.status = AnalysisStatus.AVAILABLE  # type: ignore[misc]


def test_reports_do_not_share_values() -> None:
    first = KpiReport("run-1")
    second = KpiReport("run-2")

    first.values["average_speed_kmh"] = 30.0

    assert second.values == {}
