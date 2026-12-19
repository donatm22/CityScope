import pytest
from fastapi.testclient import TestClient

from cityscope.business.scenarios.scenario_errors import ScenarioConflictError
from cityscope.data.database import Database
from cityscope.data.scenarios import ScenarioRepository
from cityscope.main import create_app

SCENARIOS = "/api/scenarios"
DETAILS = {"name": "Baseline", "duration_s": 900, "seed": 42}
FLOW = {
    "origin_edge_id": "a",
    "destination_edge_id": "d",
    "vehicles_per_hour": 100,
    "begin_s": 0,
    "end_s": 60,
}
CLOSURE = {
    "type": "DIRECTION_CLOSURE",
    "segment_id": "b",
    "start_s": 0,
    "end_s": 60,
    "exempt_classes": ["BUS"],
}
SPEED_REDUCTION = {
    "type": "SPEED_REDUCTION",
    "segment_id": "c",
    "start_s": 0,
    "end_s": 60,
    "new_speed_limit_kmh": 30,
}


@pytest.fixture
def client(tmp_path, network):
    app = create_app(Database(tmp_path / "api.db"), road_network=network)
    with TestClient(app) as client:
        yield client


def create_scenario(client):
    response = client.post(SCENARIOS, json=DETAILS)
    assert response.status_code == 201
    return response.json()


def test_create_list_get_and_update_scenario(client):
    assert client.get(SCENARIOS).json() == []
    scenario = create_scenario(client)
    url = f"{SCENARIOS}/{scenario['id']}"
    assert scenario == {
        **DETAILS,
        "id": scenario["id"],
        "status": "DRAFT",
        "traffic_flows": [],
        "restrictions": [],
    }
    assert client.get(SCENARIOS).json() == [scenario]
    assert client.get(url).json() == scenario

    details = {"name": "Updated", "duration_s": 120, "seed": 5}
    response = client.put(url, json=details)
    assert response.status_code == 200
    assert client.get(url).json() == {**scenario, **details}


def test_validate_derive_and_archive_scenario(client):
    scenario = create_scenario(client)
    url = f"{SCENARIOS}/{scenario['id']}"
    response = client.post(f"{url}/validate")
    assert response.status_code == 200
    assert response.json()["is_valid"] is False
    assert response.json()["errors"]
    assert client.get(url).json()["status"] == "DRAFT"

    flow = client.post(f"{url}/flows", json=FLOW)
    assert flow.status_code == 201
    closure = client.post(f"{url}/restrictions", json=CLOSURE)
    assert closure.status_code == 201
    assert closure.json()["type"] == "DIRECTION_CLOSURE"
    assert closure.json()["exempt_classes"] == ["BUS"]
    assert client.post(f"{url}/validate").json() == {"is_valid": True, "errors": []}
    assert client.get(url).json()["status"] == "READY"

    response = client.post(f"{url}/variants", json={"name": "Variant"})
    assert response.status_code == 201
    variant = response.json()
    assert variant["id"] != scenario["id"]
    assert variant["name"] == "Variant"
    assert variant["status"] == "DRAFT"
    assert variant["seed"] == scenario["seed"]
    assert variant["duration_s"] == scenario["duration_s"]
    assert variant["traffic_flows"] == [flow.json()]
    assert variant["restrictions"] == []

    response = client.post(f"{url}/archive")
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(url).json()["status"] == "ARCHIVED"
    assert client.put(url, json=DETAILS).status_code == 409
    assert client.post(f"{url}/validate").status_code == 409


def test_remove_flow_and_restriction_returns_scenario_to_draft(client):
    url = f"{SCENARIOS}/{create_scenario(client)['id']}"
    assert client.post(f"{url}/flows", json=FLOW).status_code == 201
    response = client.post(f"{url}/restrictions", json=SPEED_REDUCTION)
    assert response.status_code == 201
    assert response.json()["new_speed_limit_kmh"] == 30
    assert client.get(url).json()["restrictions"] == [response.json()]
    assert client.post(f"{url}/validate").json()["is_valid"] is True

    for resource in ("restrictions", "flows"):
        assert client.delete(f"{url}/{resource}/-1").status_code == 400
        response = client.delete(f"{url}/{resource}/0")
        assert response.status_code == 204
        assert response.content == b""
        assert client.get(url).json()["status"] == "DRAFT"

    scenario = client.get(url).json()
    assert scenario["traffic_flows"] == scenario["restrictions"] == []


def test_replace_design_changes_everything_at_once(client):
    url = f"{SCENARIOS}/{create_scenario(client)['id']}"
    client.post(f"{url}/flows", json={**FLOW, "vehicles_per_hour": 1})
    flow = {**FLOW, "vehicle_class": "CAR"}
    details = {"name": "Updated", "duration_s": 120, "seed": 5}
    design = {**details, "traffic_flows": [flow], "restrictions": [SPEED_REDUCTION]}

    response = client.put(f"{url}/design", json=design)

    assert response.status_code == 200
    assert response.json() == client.get(url).json()
    assert response.json()["name"] == "Updated"
    assert response.json()["status"] == "DRAFT"
    assert response.json()["traffic_flows"] == [flow]
    assert [item["segment_id"] for item in response.json()["restrictions"]] == ["c"]


def test_replace_design_keeps_the_scenario_if_a_part_is_invalid(client):
    url = f"{SCENARIOS}/{create_scenario(client)['id']}"
    before = client.get(url).json()
    design = {**DETAILS, "name": "Updated", "traffic_flows": [FLOW]}
    closure = {**CLOSURE, "segment_id": "missing"}

    response = client.put(f"{url}/design", json={**design, "restrictions": [closure]})

    assert response.status_code == 400
    assert client.get(url).json() == before
    url = f"{SCENARIOS}/999/design"
    assert client.put(url, json={**design, "restrictions": []}).status_code == 404


def test_invalid_requests_and_unknown_scenarios(client):
    assert client.get(f"{SCENARIOS}/999").status_code == 404
    assert client.post(f"{SCENARIOS}/999/flows", json=FLOW).status_code == 404
    assert client.get(f"{SCENARIOS}/{2**63}").status_code == 422
    assert client.post(SCENARIOS, json={**DETAILS, "seed": 2**63}).status_code == 422
    assert client.post(SCENARIOS, json={**DETAILS, "duration_s": 1}).status_code == 400

    url = f"{SCENARIOS}/{create_scenario(client)['id']}"
    response = client.post(f"{url}/flows", json={**FLOW, "origin_edge_id": "missing"})
    assert response.status_code == 400
    response = client.post(f"{url}/restrictions", json={**CLOSURE, "type": "UNKNOWN"})
    assert response.status_code == 422
    assert client.get(url).json()["traffic_flows"] == []
    assert client.get(url).json()["restrictions"] == []


def test_concurrent_edit_returns_conflict(client, monkeypatch):
    url = f"{SCENARIOS}/{create_scenario(client)['id']}"

    def conflict(self, scenario):
        raise ScenarioConflictError("Scenario was already changed")

    monkeypatch.setattr(ScenarioRepository, "save", conflict)
    response = client.put(url, json={**DETAILS, "name": "Updated"})
    assert response.status_code == 409
    assert client.get(url).json()["name"] == DETAILS["name"]


def test_scenario_routes_require_road_network(tmp_path):
    with TestClient(create_app(Database(tmp_path / "api.db"))) as client:
        assert SCENARIOS not in client.get("/openapi.json").json()["paths"]
