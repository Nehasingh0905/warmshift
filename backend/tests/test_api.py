"""Repeatable API contract and input validation checks."""

import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.handler import handler


class ApiContractTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health_and_openapi_contract(self):
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json(), {
            "status": "healthy",
            "application": "WarmShift API",
            "version": "1.0.0",
        })
        spec = self.client.get("/openapi.json").json()
        self.assertEqual(spec["info"]["title"], "WarmShift API")
        self.assertIn("/conditions", spec["paths"])
        self.assertIn("/shifts/analyze", spec["paths"])
        self.assertEqual(self.client.get("/docs").status_code, 200)

    def test_local_frontend_origin_is_allowed_by_cors(self):
        response = self.client.options(
            "/conditions",
            headers={
                "Origin": "http://127.0.0.1:5173",
                "Access-Control-Request-Method": "GET",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["access-control-allow-origin"], "http://127.0.0.1:5173")

    def test_lambda_handler_adapts_api_gateway_health_request(self):
        event = {
            "version": "2.0",
            "routeKey": "GET /health",
            "rawPath": "/health",
            "rawQueryString": "",
            "headers": {"host": "example.execute-api.test"},
            "requestContext": {
                "accountId": "123456789012",
                "apiId": "testapi",
                "domainName": "example.execute-api.test",
                "domainPrefix": "example",
                "http": {"method": "GET", "path": "/health", "protocol": "HTTP/1.1", "sourceIp": "127.0.0.1", "userAgent": "unit-test"},
                "requestId": "test-request",
                "routeKey": "GET /health",
                "stage": "$default",
                "time": "17/Dec/2026:00:00:00 +0000",
                "timeEpoch": 1797465600000,
            },
            "isBase64Encoded": False,
        }
        result = handler(event, None)
        self.assertEqual(result["statusCode"], 200)
        self.assertIn('"application":"WarmShift API"', result["body"])

    def test_conditions_validates_coordinates_without_calling_provider(self):
        with patch("app.api.conditions.fetch_hourly_weather", new=AsyncMock()) as fetch:
            self.assertEqual(self.client.get("/conditions", params={"lat": 91, "lon": 0}).status_code, 422)
            self.assertEqual(self.client.get("/conditions", params={"lat": 19}).status_code, 422)
            fetch.assert_not_awaited()

    def test_conditions_response_matches_documented_schema(self):
        payload = {
            "latitude": 19.0,
            "longitude": 72.8,
            "timezone": "Asia/Kolkata",
            "hourly_units": {"temperature_2m": "°C"},
            "hourly": [{"time": "2026-12-17T09:00", "temperature_2m": 27.0}],
            "air_quality": {
                "status": "unavailable",
                "source": "Open-Meteo Air Quality API",
                "hourly_units": {},
                "unavailable_reason": "Air-quality provider timed out",
            },
        }
        with patch("app.api.conditions.fetch_hourly_weather", new=AsyncMock(return_value=payload)):
            response = self.client.get("/conditions", params={"lat": 19, "lon": 72.8})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["air_quality"]["status"], "unavailable")
        self.assertIsNone(body["hourly"][0]["pm2_5"])

    def test_shift_analysis_contract_and_input_validation(self):
        forecast_hour = {
            "time": "2026-12-17T09:00",
            "temperature_2m": 22,
            "apparent_temperature": 22,
            "relative_humidity_2m": 55,
            "precipitation_probability": 0,
            "wind_speed_10m": 10,
            "visibility": 10000,
            "uv_index": 3,
            "weather_code": 1,
            "european_aqi": 20,
            "us_aqi": 40,
            "pm2_5": 10,
            "pm10": 20,
        }
        forecast = {
            "latitude": 19.0,
            "longitude": 72.8,
            "timezone": "Asia/Kolkata",
            "hourly": [forecast_hour],
            "air_quality": {"status": "available", "source": "Open-Meteo Air Quality API", "hourly_units": {}, "unavailable_reason": None},
        }
        body = {"latitude": 19, "longitude": 72.8, "date": "2026-12-17", "start_time": "09:00", "end_time": "10:00"}
        with patch("app.api.shifts.fetch_hourly_weather", new=AsyncMock(return_value=forecast)):
            response = self.client.post("/shifts/analyze", json=body)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["analysis"]["score"], 100)
        self.assertIn("not a validated", response.json()["analysis"]["explanations"][0])
        self.assertEqual(response.json()["analysis"]["hours_analyzed"], 1)
        invalid = {**body, "start_time": "10:00", "end_time": "09:00"}
        self.assertEqual(self.client.post("/shifts/analyze", json=invalid).status_code, 422)

    def test_shift_analysis_reports_missing_forecast_window(self):
        forecast = {"latitude": 19.0, "longitude": 72.8, "timezone": "Asia/Kolkata", "hourly": [], "air_quality": {"status": "unavailable"}}
        body = {"latitude": 19, "longitude": 72.8, "date": "2026-12-17", "start_time": "09:00", "end_time": "10:00"}
        with patch("app.api.shifts.fetch_hourly_weather", new=AsyncMock(return_value=forecast)):
            response = self.client.post("/shifts/analyze", json=body)
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
