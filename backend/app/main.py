"""FastAPI application entry point for WarmShift."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.conditions import router as conditions_router
from app.api.shifts import router as shifts_router

app = FastAPI(
    title="WarmShift API",
    description="Weather-aware shift planning API for the WarmShift prototype.",
    version="1.0.0",
)
allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "WARM_SHIFT_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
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
