"""Open-Meteo weather forecast client."""

from typing import Any

import httpx
from fastapi import HTTPException

OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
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
    return {
        "latitude": payload.get("latitude"),
        "longitude": payload.get("longitude"),
        "timezone": payload.get("timezone"),
        "hourly_units": payload.get("hourly_units", {}),
        "hourly": [
            {
                "time": time,
                **{field: series[index] if index < len(series) else None for field, series in values.items()},
            }
            for index, time in enumerate(times)
        ],
    }
