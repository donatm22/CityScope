import sqlite3
from pathlib import Path

import pytest

from cityscope.data.analysis import AnalysisRepository


@pytest.fixture
def repository(tmp_path: Path) -> AnalysisRepository:
    repository = AnalysisRepository(lambda: sqlite3.connect(tmp_path / "test.db"))
    repository.create_tables()
    return repository
