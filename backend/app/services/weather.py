"""Open-Meteo weather forecast client."""

from typing import Any

import httpx
from fastapi import HTTPException

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
HOURLY_FIELDS = (
    "temperature_2m",
    "apparent_temperature",
    "relative_humidity_2m",
    "precipitation_probability",
    "wind_speed_10m",
    "visibility",
    "uv_index",
    "weather_code",
)
AIR_QUALITY_FIELDS = ("european_aqi", "us_aqi", "pm2_5", "pm10")


async def fetch_hourly_weather(latitude: float, longitude: float) -> dict[str, Any]:
    """Fetch seven days of hourly weather for WGS84 coordinates."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(HOURLY_FIELDS),
        "timezone": "auto",
        "forecast_days": 7,
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
    }
    timeout = httpx.Timeout(10.0, connect=5.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(OPEN_METEO_FORECAST_URL, params=params)
            response.raise_for_status()
            payload = response.json()
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="Weather provider timed out") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="Weather provider returned an error") from exc
    except (httpx.RequestError, ValueError) as exc:
        raise HTTPException(status_code=502, detail="Could not retrieve weather data") from exc

    hourly = payload.get("hourly")
    if not isinstance(hourly, dict) or not isinstance(hourly.get("time"), list):
        raise HTTPException(status_code=502, detail="Weather provider returned an invalid response")

    times = hourly["time"]
    values = {
        field: hourly.get(field) if isinstance(hourly.get(field), list) else [None] * len(times)
        for field in HOURLY_FIELDS
    }
    weather_hourly = [
        {
            "time": time,
            **{field: series[index] if index < len(series) else None for field, series in values.items()},
        }
        for index, time in enumerate(times)
    ]
    air_quality = await fetch_hourly_air_quality(latitude, longitude)
    air_by_time = {entry["time"]: entry for entry in air_quality["hourly"]}
    for entry in weather_hourly:
        air_entry = air_by_time.get(entry["time"], {})
        for field in AIR_QUALITY_FIELDS:
            entry[field] = air_entry.get(field)

    return {
        "latitude": payload.get("latitude"),
        "longitude": payload.get("longitude"),
        "timezone": payload.get("timezone"),
        "hourly_units": payload.get("hourly_units", {}),
        "hourly": weather_hourly,
        "air_quality": {
            "status": air_quality["status"],
            "source": "Open-Meteo Air Quality API",
            "hourly_units": air_quality["hourly_units"],
            "unavailable_reason": air_quality["unavailable_reason"],
        },
    }


async def fetch_hourly_air_quality(latitude: float, longitude: float) -> dict[str, Any]:
    """Fetch air-quality values; keep the weather endpoint useful if AQ fails."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": ",".join(AIR_QUALITY_FIELDS),
        "timezone": "auto",
        "forecast_days": 5,
        "domains": "auto",
    }
    timeout = httpx.Timeout(10.0, connect=5.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(OPEN_METEO_AIR_QUALITY_URL, params=params)
            response.raise_for_status()
            payload = response.json()
    except httpx.TimeoutException:
        return {"status": "unavailable", "hourly": [], "hourly_units": {}, "unavailable_reason": "Air-quality provider timed out"}
    except httpx.HTTPStatusError:
        return {"status": "unavailable", "hourly": [], "hourly_units": {}, "unavailable_reason": "Air-quality provider returned an error"}
    except (httpx.RequestError, ValueError):
        return {"status": "unavailable", "hourly": [], "hourly_units": {}, "unavailable_reason": "Could not retrieve air-quality data"}

    hourly = payload.get("hourly")
    if not isinstance(hourly, dict) or not isinstance(hourly.get("time"), list):
        return {"status": "unavailable", "hourly": [], "hourly_units": {}, "unavailable_reason": "Air-quality provider returned an invalid response"}

    times = hourly["time"]
    values = {
        field: hourly.get(field) if isinstance(hourly.get(field), list) else [None] * len(times)
        for field in AIR_QUALITY_FIELDS
    }
    return {
        "status": "available",
        "hourly_units": payload.get("hourly_units", {}),
        "unavailable_reason": None,
        "hourly": [
            {
                "time": time,
                **{field: series[index] if index < len(series) else None for field, series in values.items()},
            }
            for index, time in enumerate(times)
        ],
    }
