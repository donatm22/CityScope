from pathlib import Path

import pytest

from cityscope.business.scenarios import ScenarioService
from cityscope.business.scenarios.scenario_validator import ScenarioValidator
from cityscope.data.database import Database
from cityscope.data.scenarios import ScenarioRepository
from tests.fakes import FakeRoadNetwork


@pytest.fixture
def network() -> FakeRoadNetwork:
    """Two ways from ``a`` to ``d``: through ``b`` or through ``c``."""

    return FakeRoadNetwork({"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []})


@pytest.fixture
def repository(tmp_path: Path) -> ScenarioRepository:
    repository = ScenarioRepository(Database(tmp_path / "test.db").connect)
    repository.create_tables()
    return repository


@pytest.fixture
def service(
    repository: ScenarioRepository, network: FakeRoadNetwork
) -> ScenarioService:
    return ScenarioService(repository, ScenarioValidator(network))
