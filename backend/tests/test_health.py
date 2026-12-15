from pathlib import Path

from fastapi.testclient import TestClient

from cityscope.data.database import Database
from cityscope.main import create_app


def test_health(tmp_path: Path):
    app = create_app(Database(tmp_path / "test.db"))
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
