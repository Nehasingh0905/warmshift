# WarmShift API

The API provides live hourly conditions and a transparent prototype analysis for an outdoor shift window. It is informational and is not a validated safety or medical assessment.

## Run locally

From the `backend/` directory:

```bash
.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Interactive OpenAPI documentation is available at `/docs`; the machine-readable contract is at `/openapi.json`.

When the frontend is served from a different origin, set `WARM_SHIFT_ALLOWED_ORIGINS` to a comma-separated list of exact trusted origins (for example, `https://warmshift.example.com`). The local Vite origins are allowed by default. Do not use a wildcard for a deployed app.

## Endpoints

### `GET /health`

Returns the API process status and version.

### `GET /conditions?lat={latitude}&lon={longitude}`

Coordinates are WGS84 degrees (`lat` from -90 to 90, `lon` from -180 to 180). Returns seven days of hourly weather and up to five days of available air-quality readings. The weather hourly list is the primary time series. Air-quality values are merged by timestamp; a missing measurement is `null`, never an invented zero. The `air_quality` object reports provider status and units.

### `POST /shifts/analyze`

Example request:

```json
{
  "latitude": 19.076,
  "longitude": 72.8777,
  "date": "2026-12-17",
  "start_time": "09:00",
  "end_time": "15:00"
}
```

Times are local to the forecast location, must be on whole hours, and overnight shifts are not supported yet. The response contains an analysis score, factor scores, hourly detail, and explanations. The weights and scoring thresholds are provisional product heuristics, not scientifically or medically validated.

## Run backend tests

From the `backend/` directory:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Tests use mocked upstream responses and do not require network access.

## AWS deployment preparation

The root `template.yaml` defines one Python 3.12 Lambda function, an API Gateway HTTP API, exact allowed frontend origins, and a 14-day CloudWatch log retention period. The Lambda adapter is `app.handler.handler`.

After installing and configuring AWS CLI, AWS SAM CLI, and Docker, from the repository root:

```bash
sam validate --lint
sam build --use-container
sam deploy --guided
```

During guided deployment, choose an explicit AWS region and supply the deployed frontend origin (for example, `https://your-frontend.example`). Review the CloudFormation change set before confirming. These commands create AWS resources and may incur charges. No AWS resources have been created by preparing this template.
