import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cityscope.business.analysis import AnalysisService, ComparisonService
from cityscope.business.auth.access_tokens import AccessTokens
from cityscope.business.auth.auth_service import AuthService
from cityscope.business.scenarios import ScenarioProvider
from cityscope.business.simulation import SimulationResultsProvider
from cityscope.data.analysis import AnalysisRepository
from cityscope.data.auth import UserRepository
from cityscope.data.database import Database
from cityscope.data.scenarios import ScenarioRepository
from cityscope.data.simulation import RunRepository
from cityscope.presentation.analysis import AnalysisController
from cityscope.presentation.auth import AuthController
from cityscope.presentation.health import router as health_router


def create_app(
    database: Database,
    scenarios: ScenarioProvider | None = None,
    results: SimulationResultsProvider | None = None,
    *,
    auth_secret: str | None = None,
) -> FastAPI:
    """Build the application and connect its modules.

    The analysis endpoints need both providers, so they are left out until the
    scenarios (M1) and simulation (M2) modules are passed in.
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
