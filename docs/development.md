# Development notes

## Backend

From the repository root, run `scripts/dev-backend.ps1` in PowerShell. The script creates `backend/.venv`, installs requirements, and starts Uvicorn with reload enabled.

## Frontend

Run `scripts/dev-frontend.ps1` in a second PowerShell terminal. Vite serves the UI at port 5173 and proxies API requests to the backend.

## API smoke checks

- `GET http://localhost:8000/health`
- `GET http://localhost:8000/api/v1/projects`
- `POST http://localhost:8000/api/v1/projects` with JSON body `{"name":"Demo project","description":"First project"}`

Interactive API documentation: `http://localhost:8000/docs`.

## Stage 01 scope

The dashboard and project creation flow are intentionally small. Audio ingestion, waveform rendering, overlapping annotation editing, label taxonomy, and dataset export are subsequent milestones.
