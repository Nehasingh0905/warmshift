"""Shift analysis API routes."""

from datetime import date as Date, time as Time
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from app.services.recommendations import analyze_shift
from app.services.weather import fetch_hourly_weather
from app.schemas import ShiftAnalysisResponse

router = APIRouter(prefix="/shifts", tags=["shifts"])


class ShiftAnalysisRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90, description="Latitude in WGS84 degrees", examples=[19.076])
    longitude: float = Field(ge=-180, le=180, description="Longitude in WGS84 degrees", examples=[72.8777])
    date: Date = Field(description="Local forecast date at the selected location", examples=["2026-12-17"])
    start_time: Time = Field(description="Shift start in the location's local time; whole hours only", examples=["09:00"])
    end_time: Time = Field(description="Shift end in the location's local time; whole hours only and later than start", examples=["15:00"])

    @model_validator(mode="after")
    def shift_must_end_after_it_starts(self) -> "ShiftAnalysisRequest":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be later than start_time; overnight shifts are not supported yet")
        if (self.start_time.minute or self.start_time.second or self.start_time.microsecond
                or self.end_time.minute or self.end_time.second or self.end_time.microsecond):
            raise ValueError("Shift times must be on whole hours for this hourly forecast prototype")
        return self


@router.post(
    "/analyze",
    response_model=ShiftAnalysisResponse,
    response_description="Explainable prototype analysis for a selected shift window",
)
async def analyze_selected_shift(request: ShiftAnalysisRequest) -> ShiftAnalysisResponse:
    """Analyze a date/time window using forecast weather and air quality."""
    forecast = await fetch_hourly_weather(request.latitude, request.longitude)
    selected = [
        hour
        for hour in forecast["hourly"]
        if hour["time"].startswith(request.date.isoformat())
        and request.start_time.hour <= int(hour["time"][11:13]) < request.end_time.hour
    ]
    if not selected:
        raise HTTPException(status_code=404, detail="No forecast hours are available for the selected shift")

    analysis = analyze_shift(selected)
    return {
        "date": request.date.isoformat(),
        "start_time": request.start_time.strftime("%H:%M"),
        "end_time": request.end_time.strftime("%H:%M"),
        "timezone": forecast["timezone"],
        "location": {"latitude": forecast["latitude"], "longitude": forecast["longitude"]},
        "air_quality_status": forecast["air_quality"]["status"],
        "analysis": analysis,
    }
