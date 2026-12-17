"""Explainable, provisional shift-window scoring heuristics."""

from collections import defaultdict
from typing import Any

WEIGHTS = {
    "temperature": 0.30,
    "wind": 0.20,
    "precipitation": 0.20,
    "visibility": 0.15,
    "air_quality": 0.15,
}


def _band_score(value: float, bands: tuple[tuple[float, int], ...]) -> int:
    for upper_bound, score in bands:
        if value <= upper_bound:
            return score
    return bands[-1][1]


def _temperature_score(value: float) -> int:
    if 18 <= value <= 28:
        return 100
    if 14 <= value < 18 or 28 < value <= 32:
        return 80
    if 8 <= value < 14 or 32 < value <= 38:
        return 55
    return 25


def score_hour(hour: dict[str, Any]) -> dict[str, int | None]:
    """Score one forecast hour; absent measurements stay unavailable."""
    apparent = hour.get("apparent_temperature")
    temperature = apparent if apparent is not None else hour.get("temperature_2m")
    wind = hour.get("wind_speed_10m")
    precipitation = hour.get("precipitation_probability")
    visibility = hour.get("visibility")
    aqi = hour.get("european_aqi")
    if aqi is None:
        aqi = hour.get("us_aqi")

    return {
        "temperature": None if temperature is None else _temperature_score(temperature),
        "wind": None if wind is None else _band_score(wind, ((20, 100), (30, 75), (40, 45), (float("inf"), 20))),
        "precipitation": None if precipitation is None else _band_score(precipitation, ((10, 100), (30, 75), (60, 45), (float("inf"), 20))),
        "visibility": None if visibility is None else _band_score(-visibility, ((-10000, 100), (-5000, 70), (-2000, 40), (float("inf"), 15))),
        "air_quality": None if aqi is None else _band_score(aqi, ((20, 100), (40, 80), (60, 60), (80, 40), (100, 20), (float("inf"), 10))),
    }


def analyze_shift(hours: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate hourly heuristic scores and explain data gaps."""
    if not hours:
        raise ValueError("The selected shift has no forecast hours")

    component_values: dict[str, list[int]] = defaultdict(list)
    hourly_scores = []
    for hour in hours:
        components = score_hour(hour)
        available = [(name, score) for name, score in components.items() if score is not None]
        denominator = sum(WEIGHTS[name] for name, _ in available)
        score = round(sum(WEIGHTS[name] * value for name, value in available) / denominator) if denominator else None
        hourly_scores.append({"time": hour["time"], "score": score, "factors": components})
        for name, value in components.items():
            if value is not None:
                component_values[name].append(value)

    averages = {
        name: round(sum(component_values[name]) / len(component_values[name])) if component_values[name] else None
        for name in WEIGHTS
    }
    scored_hours = [item["score"] for item in hourly_scores if item["score"] is not None]
    overall = round(sum(scored_hours) / len(scored_hours)) if scored_hours else None
    unavailable = [name for name in WEIGHTS if len(component_values[name]) < len(hours)]
    explanations = [
        "This is a prototype conditions indicator, not a validated safety or medical assessment.",
        "Higher values mean the available forecast inputs fall into more favourable bands defined for this prototype.",
    ]
    if unavailable:
        explanations.append("Some inputs were missing for part or all of the shift: " + ", ".join(unavailable) + ". The score uses only available inputs in each hour.")
    return {
        "score": overall,
        "label": "Insufficient data" if overall is None else "More favourable conditions" if overall >= 70 else "Mixed conditions" if overall >= 45 else "Less favourable conditions",
        "scale": "prototype heuristic, 0-100; not scientifically or medically validated",
        "weights": WEIGHTS,
        "average_factor_scores": averages,
        "hours_analyzed": len(hours),
        "hourly_analysis": hourly_scores,
        "explanations": explanations,
    }
