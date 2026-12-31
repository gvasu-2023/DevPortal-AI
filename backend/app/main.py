from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.database import init_db
from app.routers.assistant import router as assistant_router
from app.routers.retrieval import router as retrieval_router
from app.routers.scorecards import router as scorecards_router
from app.routers.services import router as services_router
from app.routers.templates import router as templates_router


FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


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

app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static",
)

app.include_router(services_router)
app.include_router(templates_router)
app.include_router(scorecards_router)
app.include_router(retrieval_router)
app.include_router(assistant_router)


@app.get("/", include_in_schema=False)
async def serve_frontend() -> FileResponse:
    """Serve the Service Catalog frontend."""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Return the API health status."""
    return {"status": "ok"}