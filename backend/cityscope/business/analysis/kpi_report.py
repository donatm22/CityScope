from dataclasses import dataclass, field
from datetime import datetime, timezone

from .analysis_status import AnalysisStatus


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class KpiReport:
    """KPI values and mean segment times of one simulation run."""

    run_id: str
    status: AnalysisStatus = AnalysisStatus.PENDING
    values: dict[str, float] = field(default_factory=dict)
    segment_times: dict[str, float] = field(default_factory=dict)
    created_at: datetime = field(default_factory=_now)
