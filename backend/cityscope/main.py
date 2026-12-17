import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cityscope.business.analysis import AnalysisService, ComparisonService
from cityscope.business.auth.access_tokens import AccessTokens
from cityscope.business.auth.auth_service import AuthService
from cityscope.business.common import RoadNetwork
from cityscope.business.scenarios import ScenarioProvider, ScenarioService
from cityscope.business.scenarios.scenario_validator import ScenarioValidator
from cityscope.business.simulation import SimulationResultsProvider
from cityscope.data.analysis import AnalysisRepository
from cityscope.data.auth import UserRepository
from cityscope.data.database import Database
from cityscope.data.scenarios import ScenarioRepository
from cityscope.data.simulation import RunRepository
from cityscope.presentation.analysis import AnalysisController
from cityscope.presentation.auth import AuthController
from cityscope.presentation.health import router as health_router
from cityscope.presentation.scenarios import ScenarioController


def create_app(
    database: Database,
    scenarios: ScenarioProvider | None = None,
    results: SimulationResultsProvider | None = None,
    *,
    auth_secret: str | None = None,
    road_network: RoadNetwork | None = None,
) -> FastAPI:
    """Build the application and connect its modules.

    Scenario editing requires a road network. Analysis requires a scenario
    provider and a simulation results provider.
    """

    analysis_repository = AnalysisRepository(database.connect)
    run_repository = RunRepository(database.connect)
    scenario_repository = ScenarioRepository(database.connect)
    users = UserRepository(database.connect)
    auth = AuthService(users, AccessTokens(auth_secret)) if auth_secret else None

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # Each module with a repository creates its tables here.
        analysis_repository.create_tables()
        run_repository.create_tables()
        scenario_repository.create_tables()
        users.create_tables()
        yield

    app = FastAPI(title="CityScope", lifespan=lifespan)
    app.include_router(health_router)
    app.include_router(AuthController(auth).router)
    if road_network is not None:
        scenario_service = ScenarioService(
            scenario_repository, ScenarioValidator(road_network)
        )
        app.include_router(ScenarioController(scenario_service).router)
        if scenarios is None:
            scenarios = scenario_service
    if scenarios is not None and results is not None:
        analysis = AnalysisService(results, analysis_repository)
        comparisons = ComparisonService(
            analysis, results, scenarios, analysis_repository
        )
        app.include_router(AnalysisController(analysis, comparisons).router)
    return app


app = create_app(
    Database.from_environment(), auth_secret=os.environ.get("CITYSCOPE_AUTH_SECRET")
)
