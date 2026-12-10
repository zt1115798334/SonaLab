# SonaLab

**声音实验室 · Audio Annotation & Dataset Management Platform**

SonaLab is a local-first audio annotation and dataset management platform. It is designed for general audio datasets, not a single sound category.

## Current milestone: Stage 03 — Annotation workspace and overlapping event editing

- Vue 3 + TypeScript + Vite frontend
- FastAPI backend with SQLite and SQLAlchemy
- WAV, MP3, and FLAC upload with signature validation
- Audio metadata extraction, search, playback, and deletion
- Local file storage separated from Git-tracked source
- Docker Compose deployment and Windows local-development scripts
- Python 3.14.8 local development target
- Independent annotation events with overlapping time intervals
- Annotation CRUD API with overlapping-event support
- On-demand per-channel waveform peak API with chunked decoding and disk cache
- Vue annotation workspace with audio selection, SVG waveform preview, native playback, playhead sync, and click-to-seek
- Annotation event CRUD UI: drag-to-create, exact time editing, status/confidence/description fields, and confirmed deletion
- Multi-lane timeline layout that displays identical and partially overlapping events independently
- Timeline zoom (1×–16×), horizontal pan, and drag-to-adjust event start/end edges
- Frontend TypeScript check and production build verified by GitHub Actions on Node.js 22
- Waveform tests for WAV/FLAC peak generation and cache behavior (GitHub Actions: 6 passed on Python 3.14.8)

## Requirements

- Python 3.14.8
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

The backend script uses the Python available as `python` on PATH and creates `backend/.venv` on first run. Verify it reports Python 3.14.8 before starting.

## Run with Docker Compose

```powershell
docker compose up --build
```

Frontend: http://localhost:8080  
Backend API: http://localhost:8000  
API docs: http://localhost:8000/docs

Stop services with `docker compose down`. Persistent database and audio files are stored in named Docker volumes.

## Configuration

Copy `.env.example` to `.env` for local customization. The default audio upload limit is 500 MB. Do not expose the development server to an untrusted network.

## Repository layout

- `frontend/` — Vue application
- `backend/` — FastAPI application, database models, and audio services
- `scripts/` — Windows local-development helpers
- `docker/` — container build files
- `docs/` — architecture and feature notes

## Product principles

1. An annotation is an independent time-bounded event.
2. Multiple events may overlap in time; no single-label-per-time-slice constraint is allowed.
3. Original audio and generated/processed artifacts are stored separately.
4. Audio assets and runtime databases are not committed to Git.

## Roadmap

- Stage 01: project foundation
- Stage 02: audio upload, library, metadata, and playback
- Stage 03: waveform annotation workspace with overlapping events
- Stage 04: label and dataset management
- Stage 05: import/export and quality checks
- Stage 06: AI-assisted pre-annotation extension points

See [docs/annotation-workspace.md](docs/annotation-workspace.md), [docs/architecture.md](docs/architecture.md), [docs/audio-library.md](docs/audio-library.md), [docs/annotations.md](docs/annotations.md), [docs/waveform.md](docs/waveform.md), and [docs/AI_HANDOFF.md](docs/AI_HANDOFF.md). The AI handoff document records confirmed decisions, current implementation status, data-model constraints, roadmap, acceptance criteria, and instructions for future AI coding assistants.
