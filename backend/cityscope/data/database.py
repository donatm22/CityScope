import os
import sqlite3
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Database:
    """The SQLite file shared by the repositories of all modules.

    Each repository gets ``connect`` and creates its own tables.
    """

    def __init__(self, path: Path) -> None:
        self._path = path

    @classmethod
    def from_environment(cls) -> "Database":
        """Use the file in CITYSCOPE_DB, or ``backend/cityscope.db``."""

        return cls(Path(os.environ.get("CITYSCOPE_DB") or BACKEND_DIR / "cityscope.db"))

    def connect(self) -> sqlite3.Connection:
        """Open a new connection. Use it on one thread only, then close it."""

        connection = sqlite3.connect(self._path)
        # SQLite checks foreign keys only when each connection asks for it.
        connection.execute("PRAGMA foreign_keys = ON")
        return connection
