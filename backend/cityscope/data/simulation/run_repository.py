import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import replace

from pydantic import TypeAdapter

from cityscope.business.simulation import SimulationRun

_run_adapter = TypeAdapter(SimulationRun)


class RunRepository:
    def __init__(self, connect: Callable[[], sqlite3.Connection]) -> None:
        self._connect = connect

    def create_tables(self) -> None:
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS simulation_runs (
                    run_id TEXT PRIMARY KEY,
                    version INTEGER NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )

    def save(self, record: SimulationRun) -> None:
        saved = replace(record, version=record.version + 1)
        payload = _run_adapter.dump_json(saved).decode()
        with closing(self._connect()) as connection, connection:
            if record.version == 0:
                cursor = connection.execute(
                    """
                    INSERT INTO simulation_runs (run_id, version, payload)
                    VALUES (?, ?, ?) ON CONFLICT (run_id) DO NOTHING
                    """,
                    (record.run_id, saved.version, payload),
                )
            else:
                cursor = connection.execute(
                    """
                    UPDATE simulation_runs SET version = ?, payload = ?
                    WHERE run_id = ? AND version = ?
                    """,
                    (saved.version, payload, record.run_id, record.version),
                )
            if cursor.rowcount != 1:
                raise RuntimeError(f"Stale simulation run {record.run_id}")
        record.version = saved.version

    def find_by_id(self, run_id: str) -> SimulationRun | None:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT payload FROM simulation_runs WHERE run_id = ?", (run_id,)
            ).fetchone()
        return None if row is None else _run_adapter.validate_json(row[0])
