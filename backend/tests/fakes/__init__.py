"""In-memory stand-ins for the M1 and M2 interfaces, for use in tests."""

from .fake_scenario_provider import FakeScenarioProvider
from .fake_simulation_results_provider import FakeSimulationResultsProvider

__all__ = ["FakeScenarioProvider", "FakeSimulationResultsProvider"]
