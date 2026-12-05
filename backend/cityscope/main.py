from fastapi import FastAPI

from cityscope.presentation.health import router as health_router

app = FastAPI(title="CityScope")
app.include_router(health_router)
