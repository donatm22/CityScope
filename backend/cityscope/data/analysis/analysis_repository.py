import json
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import replace
from datetime import datetime

from cityscope.business.analysis.analysis_status import AnalysisStatus
from cityscope.business.analysis.comparability import Comparability
from cityscope.business.analysis.kpi_report import KpiReport
from cityscope.business.analysis.scenario_comparison import ScenarioComparison

_SCHEMA = """
CREATE TABLE IF NOT EXISTS kpi_reports (
    run_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    kpi_values TEXT NOT NULL,
    segment_times TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS scenario_comparisons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    comparability TEXT NOT NULL,
    baseline_run_id TEXT NOT NULL REFERENCES kpi_reports (run_id),
    variant_run_id TEXT NOT NULL REFERENCES kpi_reports (run_id),
    deltas TEXT NOT NULL,
    segment_deltas TEXT NOT NULL
);
"""


class AnalysisRepository:
    """Stores KPI reports and comparisons in SQLite.

    KPI values are stored as JSON, so a new KPI does not change the tables.
    Every operation opens its own connection, because analyses run on a
    background thread and SQLite connections belong to one thread.
    """

    def __init__(self, connect: Callable[[], sqlite3.Connection]) -> None:
        self._connect = connect

    def create_tables(self) -> None:
        with self._transaction() as connection:
            connection.executescript(_SCHEMA)

    def save_report(self, report: KpiReport) -> None:
        """Save the report, replacing an earlier one for the same run."""

        with self._transaction() as connection:
            connection.execute(
                """
                INSERT INTO kpi_reports
                    (run_id, status, kpi_values, segment_times, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (run_id) DO UPDATE SET
                    status = excluded.status,
                    kpi_values = excluded.kpi_values,
                    segment_times = excluded.segment_times,
                    created_at = excluded.created_at
                """,
                (
                    report.run_id,
                    report.status.value,
                    json.dumps(report.values),
                    json.dumps(report.segment_times),
                    report.created_at.isoformat(),
                ),
            )

    def find_report(self, run_id: str) -> KpiReport | None:
        with self._transaction() as connection:
            return _select_report(connection, run_id)

    def list_statuses(self) -> list[tuple[str, AnalysisStatus]]:
        """Return the run id and status of every report, the newest first."""

        with self._transaction() as connection:
            rows = connection.execute(
                "SELECT run_id, status FROM kpi_reports ORDER BY created_at DESC, rowid DESC"
            ).fetchall()
        return [(run_id, AnalysisStatus(status)) for run_id, status in rows]

    def save_comparison(self, comparison: ScenarioComparison) -> ScenarioComparison:
        """Save a new comparison and return it with its id."""

        with self._transaction() as connection:
            cursor = connection.execute(
                """
                INSERT INTO scenario_comparisons
                    (title, comparability, baseline_run_id, variant_run_id,
                     deltas, segment_deltas)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    comparison.title,
                    comparison.comparability.value,
                    comparison.baseline.run_id,
                    comparison.variant.run_id,
                    json.dumps(comparison.deltas),
                    json.dumps(comparison.segment_deltas),
                ),
            )
            return replace(comparison, id=cursor.lastrowid)

    def find_comparison(self, comparison_id: int) -> ScenarioComparison | None:
        with self._transaction() as connection:
            row = connection.execute(
                """
                SELECT title, comparability, baseline_run_id, variant_run_id,
                       deltas, segment_deltas
                FROM scenario_comparisons WHERE id = ?
                """,
                (comparison_id,),
            ).fetchone()
            if row is None:
                return None
            title, comparability, baseline_id, variant_id, deltas, segment_deltas = row
            baseline = _select_report(connection, baseline_id)
            variant = _select_report(connection, variant_id)

        if baseline is None or variant is None:
            raise RuntimeError(f"Comparison {comparison_id} has no saved reports")
        return ScenarioComparison(
            title=title,
            comparability=Comparability(comparability),
            baseline=baseline,
            variant=variant,
            deltas=json.loads(deltas),
            segment_deltas=json.loads(segment_deltas),
            id=comparison_id,
        )

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        with closing(self._connect()) as connection, connection:
            yield connection


def _select_report(connection: sqlite3.Connection, run_id: str) -> KpiReport | None:
    row = connection.execute(
        """
        SELECT status, kpi_values, segment_times, created_at
        FROM kpi_reports WHERE run_id = ?
        """,
        (run_id,),
    ).fetchone()
    if row is None:
        return None
    status, values, segment_times, created_at = row
    return KpiReport(
        run_id=run_id,
        status=AnalysisStatus(status),
        values=json.loads(values),
        segment_times=json.loads(segment_times),
        created_at=datetime.fromisoformat(created_at),
    )
