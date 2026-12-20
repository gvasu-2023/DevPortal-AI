from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI

from app.database import init_db
from app.routers.services import router as services_router


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Initialize application resources during startup."""
    init_db()
    yield


app = FastAPI(
    title="DevPortal AI API",
    description="Backend API for the DevPortal AI research project.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(services_router)


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Return the API health status."""
    return {"status": "ok"}