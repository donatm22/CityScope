import pytest

from tests.fakes import FakeRoadNetwork


@pytest.fixture
def network() -> FakeRoadNetwork:
    """Two ways from ``a`` to ``d``: through ``b`` or through ``c``."""

    return FakeRoadNetwork({"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []})
