from dataclasses import dataclass, field

from .comparability import Comparability
from .kpi_report import KpiReport


@dataclass(frozen=True)
class ScenarioComparison:
    """Differences between a baseline run and a variant run.

    Every delta is ``variant - baseline``. ``id`` is None until the comparison
    is saved.
    """

    title: str
    comparability: Comparability
    baseline: KpiReport
    variant: KpiReport
    deltas: dict[str, float] = field(default_factory=dict)
    segment_deltas: dict[str, float] = field(default_factory=dict)
    id: int | None = None

    def percent_change(self, kpi: str) -> float | None:
        """Return the change of a KPI in percent, or None if the baseline is 0."""

        baseline = self.baseline.values[kpi]
        if baseline == 0:
            return None
        return 100 * self.deltas[kpi] / baseline

    def most_affected_segments(self, n: int) -> list[str]:
        """Return up to ``n`` segments that became slower, the slowest first.

        Raises:
            ValueError: If ``n`` is negative.
        """

        if n < 0:
            raise ValueError("n must not be negative")
        slower = [item for item in self.segment_deltas.items() if item[1] > 0]
        # Equal deltas are ordered by id so the result is always the same.
        slower.sort(key=lambda item: (-item[1], item[0]))
        return [segment_id for segment_id, _ in slower[:n]]
