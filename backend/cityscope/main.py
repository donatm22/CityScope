from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cityscope.data.analysis import AnalysisRepository
from cityscope.data.database import Database
from cityscope.presentation.health import router as health_router


def create_app(database: Database) -> FastAPI:
    """Build the application and connect its modules."""

    analysis_repository = AnalysisRepository(database.connect)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # Each module with a repository creates its tables here.
        analysis_repository.create_tables()
        yield

    app = FastAPI(title="CityScope", lifespan=lifespan)
    app.include_router(health_router)
    return app


app = create_app(Database.from_environment())
