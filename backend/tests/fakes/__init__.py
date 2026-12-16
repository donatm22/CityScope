"""In-memory stand-ins for the shared and module interfaces, for use in tests."""

from .fake_road_network import FakeRoadNetwork
from .fake_scenario_provider import FakeScenarioProvider
from .fake_simulation_results_provider import FakeSimulationResultsProvider

__all__ = ["FakeRoadNetwork", "FakeScenarioProvider", "FakeSimulationResultsProvider"]
