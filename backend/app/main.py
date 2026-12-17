"""FastAPI application entry point for WarmShift."""

from fastapi import FastAPI

from app.api.conditions import router as conditions_router
from app.api.shifts import router as shifts_router

app = FastAPI(
    title="WarmShift API",
    description="Weather-aware shift planning API for the WarmShift prototype.",
    version="1.0.0",
)
app.include_router(conditions_router)
app.include_router(shifts_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    """Report whether the WarmShift API process is responding."""
    return {
        "status": "healthy",
        "application": "WarmShift API",
        "version": "1.0.0",
    }
