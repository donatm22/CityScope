import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cityscope.data.database import BACKEND_DIR, Database
from cityscope.main import create_app


def database_file(database: Database) -> Path:
    with closing(database.connect()) as connection:
        return Path(connection.execute("PRAGMA database_list").fetchone()[2])


def test_connections_share_the_file_and_check_foreign_keys(tmp_path: Path) -> None:
    database = Database(tmp_path / "test.db")
    with closing(database.connect()) as connection, connection:
        connection.execute("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
        connection.execute("CREATE TABLE child (id INTEGER REFERENCES parent (id))")

    with closing(database.connect()) as connection, connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO child VALUES (1)")


def test_file_can_be_set_in_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CITYSCOPE_DB", str(tmp_path / "other.db"))

    assert database_file(Database.from_environment()).samefile(tmp_path / "other.db")


def test_default_file_is_in_the_backend_folder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CITYSCOPE_DB", raising=False)

    assert Database.from_environment()._path == BACKEND_DIR / "cityscope.db"
    assert (BACKEND_DIR / "requirements.txt").is_file()


def test_tables_are_created_when_the_app_starts(tmp_path: Path) -> None:
    database = Database(tmp_path / "test.db")
    with TestClient(create_app(database)):
        pass

    with closing(database.connect()) as connection:
        rows = connection.execute("SELECT name FROM sqlite_master").fetchall()
    tables = {name for (name,) in rows}
    assert {
        "kpi_reports",
        "scenario_comparisons",
        "scenarios",
        "simulation_runs",
    } <= tables
