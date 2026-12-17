from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest
from fakes import FakeScenarioProvider, FakeSimulationResultsProvider
from fastapi.testclient import TestClient

from cityscope.business.analysis import AnalysisService
from cityscope.business.scenarios import ScenarioSnapshot
from cityscope.business.simulation import RunInfo, RunStatus, TripRecord
from cityscope.data.analysis import AnalysisRepository
from cityscope.data.database import Database
from cityscope.main import create_app

BASELINE = RunInfo("base", 1, RunStatus.COMPLETED, "prishtina", 900, 42, "abc")


def make_trip(time_s: float) -> TripRecord:
    return TripRecord("v", "CAR", 0, time_s, 1000, time_s, 0, 0, True, [("a", time_s)])


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    """An app with two analyzed runs, one waiting and one on another network."""

    scenarios = FakeScenarioProvider()
    scenarios.add_scenario(ScenarioSnapshot(1, "Trafiku normal", 900, 42, (), ()))
    results = FakeSimulationResultsProvider()
    results.add_run(BASELINE, [make_trip(100)])
    results.add_run(replace(BASELINE, run_id="variant"), [make_trip(125)])
    results.add_run(replace(BASELINE, run_id="waiting", status=RunStatus.RUNNING))
    results.add_run(replace(BASELINE, run_id="elsewhere", network_id="other"))

    database = Database(tmp_path / "test.db")
    with TestClient(create_app(database, scenarios, results)) as client:
        analysis = AnalysisService(results, AnalysisRepository(database.connect))
        for run_id in ("base", "variant", "elsewhere"):
            analysis.analyze_run(run_id)
        yield client


def test_analyzed_runs_are_listed_from_the_newest(client: TestClient) -> None:
    response = client.get("/api/analysis/runs")

    assert response.status_code == 200
    runs = response.json()
    assert [run["run_id"] for run in runs] == ["elsewhere", "variant", "base"]
    assert runs[2] == {
        "run_id": "base",
        "scenario_id": 1,
        "scenario_name": "Trafiku normal",
        "duration_s": 900,
        "finished_at": None,
        "status": "AVAILABLE",
    }


def test_report_is_returned(client: TestClient) -> None:
    response = client.get("/api/analysis/runs/base")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "AVAILABLE"
    assert body["values"] == {"average_speed_kmh": 36.0, "average_travel_time_s": 100.0}
    assert body["segment_times"] == {"a": 100.0}


def test_unknown_and_unfinished_runs_have_different_errors(client: TestClient) -> None:
    assert client.get("/api/analysis/runs/nothing").status_code == 404
    assert client.get("/api/analysis/runs/waiting").status_code == 409


def test_comparison_is_created(client: TestClient) -> None:
    response = client.post(
        "/api/analysis/comparisons",
        json={"baseline_id": "base", "variant_id": "variant"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Trafiku normal / Trafiku normal"
    assert body["comparability"] == "FULL"
    assert body["baseline"]["run_id"] == "base"
    assert body["variant"]["run_id"] == "variant"
    assert body["deltas"]["average_travel_time_s"] == 25.0
    assert body["percent_changes"]["average_travel_time_s"] == 25.0
    assert body["segment_deltas"] == {"a": 25.0}
    assert body["most_affected_segments"] == ["a"]


@pytest.mark.parametrize("variant_id", ["nothing", "waiting", "elsewhere"])
def test_runs_that_cannot_be_compared_are_rejected(
    client: TestClient, variant_id: str
) -> None:
    response = client.post(
        "/api/analysis/comparisons",
        json={"baseline_id": "base", "variant_id": variant_id},
    )

    assert response.status_code == 400
    assert variant_id in response.json()["detail"]


def test_comparison_is_downloaded_as_csv(client: TestClient) -> None:
    comparison_id = client.post(
        "/api/analysis/comparisons",
        json={"baseline_id": "base", "variant_id": "variant"},
    ).json()["id"]

    response = client.get(f"/api/analysis/comparisons/{comparison_id}/export")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert f"comparison-{comparison_id}.csv" in response.headers["content-disposition"]
    assert "average_travel_time_s,100.0,125.0,25.0,25.0" in response.text


def test_export_errors(client: TestClient) -> None:
    url = "/api/analysis/comparisons/999/export"

    assert client.get(url).status_code == 404
    assert client.get(url, params={"format": "pdf"}).status_code == 422


def test_results_need_a_token_when_login_is_enabled(tmp_path: Path) -> None:
    app = create_app(Database(tmp_path / "test.db"), auth_secret="s" * 32)
    with TestClient(app) as client:
        assert client.get("/api/analysis/runs").status_code == 401
        assert client.get("/api/analysis/runs/base").status_code == 401
