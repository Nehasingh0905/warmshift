"""Stable response models for the public WarmShift API."""

from typing import Literal

from pydantic import BaseModel


class HourlyConditions(BaseModel):
    time: str
    temperature_2m: float | None = None
    apparent_temperature: float | None = None
    relative_humidity_2m: float | None = None
    precipitation_probability: float | None = None
    wind_speed_10m: float | None = None
    visibility: float | None = None
    uv_index: float | None = None
    weather_code: int | None = None
    european_aqi: float | None = None
    us_aqi: float | None = None
    pm2_5: float | None = None
    pm10: float | None = None


class AirQualityInfo(BaseModel):
    status: Literal["available", "unavailable"]
    source: str
    hourly_units: dict[str, str]
    unavailable_reason: str | None = None


class ConditionsResponse(BaseModel):
    latitude: float | None
    longitude: float | None
    timezone: str | None
    hourly_units: dict[str, str]
    hourly: list[HourlyConditions]
    air_quality: AirQualityInfo


class ShiftHourlyAnalysis(BaseModel):
    time: str
    score: int | None
    factors: dict[str, int | None]


class ShiftAnalysis(BaseModel):
    score: int | None
    label: str
    scale: str
    weights: dict[str, float]
    average_factor_scores: dict[str, int | None]
    hours_analyzed: int
    hourly_analysis: list[ShiftHourlyAnalysis]
    explanations: list[str]


class ShiftAnalysisResponse(BaseModel):
    date: str
    start_time: str
    end_time: str
    timezone: str | None
    location: dict[str, float | None]
    air_quality_status: Literal["available", "unavailable"]
    analysis: ShiftAnalysis
