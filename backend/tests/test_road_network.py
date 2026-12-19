import shutil
from itertools import pairwise
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cityscope.business.common.road_network import Period, RoadNetworkService
from cityscope.data.database import BACKEND_DIR, Database
from cityscope.main import create_app

ROADS = "/api/road-network"


@pytest.fixture(scope="module")
def network() -> RoadNetworkService:
    return RoadNetworkService(BACKEND_DIR / "network/prishtina.net.xml")


@pytest.fixture
def client(tmp_path: Path, network: RoadNetworkService):
    app = create_app(Database(tmp_path / "api.db"), road_network=network)
    with TestClient(app) as client:
        yield client


def test_segments_describe_the_road(client):
    features = client.get(f"{ROADS}/segments").json()["features"]
    roads = {item["id"]: item["properties"] for item in features}

    assert all(
        road["length_m"] >= 0 and road["lanes"] >= 1 and road["priority"] >= 0
        for road in roads.values()
    )
    two_way = [road for road in roads.values() if road["opposite_id"]]
    assert two_way
    for road in two_way:
        opposite = roads[road["opposite_id"]]
        assert opposite["name"] == road["name"]


def test_normal_traffic_can_be_simulated(client, network):
    traffic = client.get(f"{ROADS}/traffic").json()

    assert traffic
    for route in traffic:
        assert route["vehicles_per_hour"].keys() == set(Period)
        assert min(route["vehicles_per_hour"].values()) >= 1
        assert route["segment_ids"][0] == route["origin_edge_id"]
        assert route["segment_ids"][-1] == route["destination_edge_id"]
        assert network.has_route(route["origin_edge_id"], route["destination_edge_id"], ())


@pytest.mark.parametrize("street", ["Rrethi i Madh", "Bulevardi Bill Klinton"])
def test_roads_outside_the_center_have_traffic(client, street):
    features = client.get(f"{ROADS}/segments").json()["features"]
    traffic = client.get(f"{ROADS}/traffic").json()

    segments = {
        item["id"] for item in features if item["properties"]["name"] == street
    }
    assert any(segments.intersection(route["segment_ids"]) for route in traffic)


def test_network_without_traffic_file_has_no_traffic(tmp_path):
    other = shutil.copy(BACKEND_DIR / "network/prishtina.net.xml", tmp_path)

    assert RoadNetworkService(Path(other)).normal_traffic == ()


def test_route_is_connected(client, network):
    traffic = network.normal_traffic[0]
    params = {
        "origin_id": traffic.origin_edge_id,
        "destination_id": traffic.destination_edge_id,
    }

    response = client.get(f"{ROADS}/route", params=params)

    assert response.status_code == 200
    segment_ids = response.json()["segment_ids"]
    assert tuple(segment_ids) == traffic.segment_ids
    for first, second in pairwise(segment_ids):
        assert (
            network.get_segment(first).getToNode()
            == network.get_segment(second).getFromNode()
        )


def test_unknown_route_returns_not_found(client):
    params = {"origin_id": "missing", "destination_id": "missing"}

    assert client.get(f"{ROADS}/route", params=params).status_code == 404
