from fastapi import FastAPI

app = FastAPI(
    title="DevPortal AI API",
    description="Backend API for the DevPortal AI research project.",
    version="0.1.0",
)


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Return the API health status."""
    return {"status": "ok"}