"""Weather service tests using mocked Open-Meteo HTTP responses."""

import asyncio
import unittest
from unittest.mock import patch

import httpx

from app.services.recommendations import analyze_shift, score_hour
from app.services.weather import fetch_hourly_weather


def weather_payload():
    return {
        "latitude": 19.0,
        "longitude": 72.8,
        "timezone": "Asia/Kolkata",
        "hourly_units": {"temperature_2m": "°C"},
        "hourly": {
            "time": ["2026-12-17T09:00", "2026-12-17T10:00"],
            "temperature_2m": [27.0, 28.0],
            "apparent_temperature": [25.0, 26.0],
            "relative_humidity_2m": [60, 55],
            "precipitation_probability": [0, 10],
            "wind_speed_10m": [8, 10],
            "visibility": [10000, 9000],
            "uv_index": [2, 3],
            "weather_code": [1, 2],
        },
    }


class WeatherServiceTests(unittest.TestCase):
    def test_weather_and_air_quality_are_joined_by_timestamp(self):
        def handler(request):
            if request.url.host == "air-quality-api.open-meteo.com":
                return httpx.Response(200, json={
                    "hourly_units": {"european_aqi": "EAQI", "pm2_5": "μg/m³"},
                    "hourly": {
                        "time": ["2026-12-17T09:00"],
                        "european_aqi": [24],
                        "pm2_5": [12.5],
                    },
                })
            return httpx.Response(200, json=weather_payload())

        transport = httpx.MockTransport(handler)
        client_factory = httpx.AsyncClient
        with patch("app.services.weather.httpx.AsyncClient", side_effect=lambda **kwargs: client_factory(transport=transport, **kwargs)):
            result = asyncio.run(fetch_hourly_weather(19.0, 72.8))

        self.assertEqual(result["air_quality"]["status"], "available")
        self.assertEqual(result["hourly"][0]["european_aqi"], 24)
        self.assertEqual(result["hourly"][0]["pm2_5"], 12.5)
        self.assertIsNone(result["hourly"][0]["pm10"])
        self.assertIsNone(result["hourly"][1]["european_aqi"])
        self.assertEqual(result["hourly"][1]["temperature_2m"], 28.0)

    def test_air_quality_provider_error_does_not_discard_weather(self):
        def handler(request):
            if request.url.host == "air-quality-api.open-meteo.com":
                return httpx.Response(503, json={"error": True})
            return httpx.Response(200, json=weather_payload())

        transport = httpx.MockTransport(handler)
        client_factory = httpx.AsyncClient
        with patch("app.services.weather.httpx.AsyncClient", side_effect=lambda **kwargs: client_factory(transport=transport, **kwargs)):
            result = asyncio.run(fetch_hourly_weather(19.0, 72.8))

        self.assertEqual(result["air_quality"]["status"], "unavailable")
        self.assertEqual(len(result["hourly"]), 2)
        self.assertTrue(all(hour["european_aqi"] is None for hour in result["hourly"]))
        self.assertIn("returned an error", result["air_quality"]["unavailable_reason"])


class RecommendationTests(unittest.TestCase):
    def test_temperature_boundaries_and_absent_data(self):
        self.assertEqual(score_hour({"apparent_temperature": 18})["temperature"], 100)
        self.assertEqual(score_hour({"apparent_temperature": 28})["temperature"], 100)
        self.assertEqual(score_hour({"apparent_temperature": 5})["temperature"], 25)
        self.assertIsNone(score_hour({})["temperature"])

    def test_all_missing_inputs_produce_insufficient_data(self):
        result = analyze_shift([{"time": "2026-12-17T09:00"}])
        self.assertIsNone(result["score"])
        self.assertEqual(result["label"], "Insufficient data")
        self.assertIn("air_quality", result["explanations"][2])


if __name__ == "__main__":
    unittest.main()
