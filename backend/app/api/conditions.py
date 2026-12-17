"""Weather conditions API routes."""

from fastapi import APIRouter, Query
from app.schemas import ConditionsResponse
from app.services.weather import fetch_hourly_weather

router = APIRouter(tags=["conditions"])


@router.get(
    "/conditions",
    response_model=ConditionsResponse,
    response_description="Hourly weather and air-quality forecast",
)
async def get_conditions(
    lat: float = Query(..., ge=-90, le=90, description="Latitude in WGS84 degrees"),
    lon: float = Query(..., ge=-180, le=180, description="Longitude in WGS84 degrees"),
) -> ConditionsResponse:
    """Return hourly weather for coordinates from Open-Meteo."""
    return await fetch_hourly_weather(lat, lon)
