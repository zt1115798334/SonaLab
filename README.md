# SonaLab

**声音实验室 · Audio Annotation & Dataset Management Platform**

SonaLab is a local-first audio annotation and dataset management platform. The first milestone establishes the application foundation; audio ingestion and overlapping timeline annotations will be delivered in later milestones.

## Current milestone: Stage 01 — Foundation

- Vue 3 + TypeScript + Vite frontend
- FastAPI backend with health and project API foundations
- SQLite database, SQLAlchemy 2.x, and schema initialization
- Docker Compose deployment and Windows local-development scripts
- Single-user local mode (no account system in this milestone)

## Requirements

- Python 3.12+
- Node.js 20+
- npm
- Docker Desktop (optional, for container deployment)

## Run locally on Windows

Open PowerShell in the repository:

```powershell
.\scripts\dev-backend.ps1
```

In a second terminal:

```powershell
.\scripts\dev-frontend.ps1
```

Frontend: http://localhost:5173  
Backend API: http://localhost:8000  
API docs: http://localhost:8000/docs

The backend script creates a local virtual environment and installs Python dependencies on first run. The frontend script installs npm dependencies when needed.

## Run with Docker Compose

```powershell
docker compose up --build
```

Frontend: http://localhost:8080  
Backend API: http://localhost:8000  
API docs: http://localhost:8000/docs

Stop services with `docker compose down`. Persistent application data is stored in the Docker volume `sonalab-data`.

## Configuration

Copy `.env.example` to `.env` for local customization. Defaults are suitable for local development. Do not expose the development server to an untrusted network.

## Repository layout

- `frontend/` — Vue application
- `backend/` — FastAPI application and persistence layer
- `scripts/` — Windows local-development helpers
- `docker/` — container build files
- `docs/` — architecture and development notes

## Product principles

1. An annotation is an independent time-bounded event.
2. Multiple events may overlap in time; no single-label-per-time-slice constraint is allowed.
3. Original audio and generated/processed artifacts will be stored separately.
4. Audio assets and runtime databases are not committed to Git.

## Roadmap

- Stage 01: project foundation and runnable skeleton
- Stage 02: audio upload, library, metadata, and playback
- Stage 03: waveform annotation workspace with overlapping events
- Stage 04: label and dataset management
- Stage 05: import/export and quality checks
- Stage 06: AI-assisted pre-annotation extension points

See [docs/architecture.md](docs/architecture.md) for the initial architecture.
