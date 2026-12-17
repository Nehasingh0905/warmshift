# WarmShift

WarmShift is a weather-aware shift-planning tool for outdoor workers and people planning outdoor shifts. It presents current and forecast conditions so a person can compare possible locations and shift windows, see the factors behind a simple comparison, and make their own choice.

## Fixed stack

- Frontend: React and TypeScript
- Backend: Python 3.12 on AWS Lambda
- API: Amazon API Gateway
- Saved plans: Amazon DynamoDB
- Logs: Amazon CloudWatch
- Weather and air quality: Open-Meteo

## Setup status

- Local Git repository initialized on `main`; no remote is configured.
- React + TypeScript frontend scaffolded with Vite in `frontend/`.
- Python 3.12 is available as `python3.12` on this Mac.
- Backend and AWS resources have not been set up yet.

## Informational use

WarmShift is an informational comparison tool. It is not a safety assessment, official warning, or instruction to work. Users and employers must follow local regulations and official alerts.
