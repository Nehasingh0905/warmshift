"""Shift analysis API routes."""

from datetime import date, time
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from app.services.recommendations import analyze_shift
from app.services.weather import fetch_hourly_weather

router = APIRouter(prefix="/shifts", tags=["shifts"])


class ShiftAnalysisRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    date: date
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def shift_must_end_after_it_starts(self) -> "ShiftAnalysisRequest":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be later than start_time; overnight shifts are not supported yet")
        if self.start_time.minute or self.end_time.minute:
            raise ValueError("Shift times must be on whole hours for this hourly forecast prototype")
        return self


@router.post("/analyze")
async def analyze_selected_shift(request: ShiftAnalysisRequest) -> dict[str, Any]:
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
