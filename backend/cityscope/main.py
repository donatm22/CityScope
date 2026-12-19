import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI
from starlette.concurrency import run_in_threadpool

from cityscope.business.analysis import (
    AnalysisService,
    AnalysisTrigger,
    ComparisonService,
)
from cityscope.business.auth.access_tokens import AccessTokens
from cityscope.business.auth.auth_service import AuthService
from cityscope.business.common import RoadNetwork
from cityscope.business.common.road_network import RoadNetworkService
from cityscope.business.scenarios import ScenarioProvider, ScenarioService
from cityscope.business.scenarios.scenario_service import StoredScenarioProvider
from cityscope.business.scenarios.scenario_validator import ScenarioValidator
from cityscope.business.simulation import (
    RunEventPublisher,
    RunExecutor,
    SimulationResultsProvider,
)
from cityscope.business.simulation.simulation_service import SimulationService
from cityscope.data.analysis import AnalysisRepository
from cityscope.data.auth import UserRepository
from cityscope.data.database import BACKEND_DIR, Database
from cityscope.data.scenarios import ScenarioRepository
from cityscope.data.simulation import RunRepository
from cityscope.presentation.analysis import AnalysisController
from cityscope.presentation.auth import AuthController
from cityscope.presentation.health import router as health_router
from cityscope.presentation.road_network_controller import RoadNetworkController
from cityscope.presentation.scenarios import ScenarioController
from cityscope.presentation.simulation_controller import SimulationController


def create_app(
    database: Database,
    scenarios: ScenarioProvider | None = None,
    results: SimulationResultsProvider | None = None,
    *,
    auth_secret: str | None = None,
    road_network: RoadNetwork | None = None,
    network_file: Path | None = None,
    runs_dir: Path = BACKEND_DIR / "runs",
) -> FastAPI:
    """Build the application and connect its modules.

    Scenario editing requires a road network, and starting simulations requires
    a SUMO network file. Tests can replace the scenarios (M1) or the results
    (M2) with fake providers.
    """

    analysis_repository = AnalysisRepository(database.connect)
    run_repository = RunRepository(database.connect)
    scenario_repository = ScenarioRepository(database.connect)
    users = UserRepository(database.connect)
    auth = AuthService(users, AccessTokens(auth_secret)) if auth_secret else None
    auth_controller = AuthController(auth)
    network = network_file.resolve() if network_file else None
    if scenarios is None:
        scenarios = StoredScenarioProvider(scenario_repository)
    publisher = RunEventPublisher()
    executor = (
        RunExecutor(run_repository, publisher, network, runs_dir.resolve())
        if network is not None
        else None
    )
    simulation = SimulationService(
        run_repository,
        runs_dir,
        scenarios=scenarios,
        executor=executor,
        network_file=network,
    )
    if results is None:
        results = simulation
    analysis = AnalysisService(results, analysis_repository)
    comparisons = ComparisonService(analysis, results, scenarios, analysis_repository)
    publisher.subscribe(AnalysisTrigger(analysis))

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # Each module with a repository creates its tables here.
        analysis_repository.create_tables()
        run_repository.create_tables()
        scenario_repository.create_tables()
        users.create_tables()
        try:
            yield
        finally:
            if executor is not None:
                await run_in_threadpool(executor.shutdown)

    app = FastAPI(title="CityScope", lifespan=lifespan)
    app.include_router(health_router)
    if isinstance(road_network, RoadNetworkService):
        app.include_router(RoadNetworkController(road_network).router)
    app.include_router(auth_controller.router)
    app.include_router(
        SimulationController(simulation, auth_controller if auth else None).router
    )
    if road_network is not None:
        scenario_service = ScenarioService(
            scenario_repository, ScenarioValidator(road_network)
        )
        app.include_router(ScenarioController(scenario_service).router)
    # Results need the same access token as the simulations they come from.
    app.include_router(
        AnalysisController(analysis, comparisons).router,
        dependencies=[Depends(auth_controller.require_user)] if auth else [],
    )
    return app


_network_file = Path(
    os.environ.get("CITYSCOPE_SUMO_NETWORK")
    or BACKEND_DIR / "network/prishtina.net.xml"
)
app = create_app(
    Database.from_environment(),
    auth_secret=os.environ.get("CITYSCOPE_AUTH_SECRET"),
    network_file=_network_file,
    road_network=RoadNetworkService(_network_file) if _network_file.is_file() else None,
    runs_dir=Path(os.environ.get("CITYSCOPE_RUNS_DIR") or BACKEND_DIR / "runs"),
)
