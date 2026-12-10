# Development notes

## Requirements

- Python 3.14.8
- Node.js 20+
- npm
- Docker Desktop (optional)

## Backend

From the repository root, run `scripts/dev-backend.ps1` in PowerShell. The script creates `backend/.venv`, installs requirements, and starts Uvicorn with reload enabled. The script uses the `python` executable on PATH; verify it is Python 3.14.8.

## Frontend

Run `scripts/dev-frontend.ps1` in a second PowerShell terminal. Vite serves the UI at port 5173 and proxies API requests to the backend.

## Audio library API smoke checks

- `GET http://localhost:8000/health`
- `GET http://localhost:8000/api/v1/audio-files`
- `POST http://localhost:8000/api/v1/audio-files` as multipart form data with field `file`
- `GET http://localhost:8000/api/v1/audio-files/{id}/content`
- `DELETE http://localhost:8000/api/v1/audio-files/{id}`

Interactive API documentation: `http://localhost:8000/docs`.

## Upload behavior

WAV, MP3, and FLAC are supported. Uploads are streamed to disk in 1 MiB chunks, capped by `SONALAB_MAX_AUDIO_FILE_SIZE_MB` (default 500 MB), signature-checked, and parsed for metadata. Original audio files are stored in `storage/raw/`.

## Annotation API — Stage 03 backend foundation

The backend now stores independent annotation events. Overlapping intervals are explicitly allowed.

- GET /api/v1/audio-files/{audio_file_id}/annotations
- POST /api/v1/audio-files/{audio_file_id}/annotations
- PATCH /api/v1/annotations/{annotation_id}
- DELETE /api/v1/annotations/{annotation_id}

Install development dependencies and run tests from the backend directory:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

The tests use an isolated in-memory SQLite database. They cover two annotations with identical time intervals, invalid/out-of-duration intervals, update, and delete. GitHub Actions workflow .github/workflows/backend-tests.yml runs this suite on Python 3.14.8 for pushes and pull requests. Latest confirmed run: run #4 (ID 48488880008), success, 3 passed and 1 Starlette deprecation warning. This was a GitHub-hosted Ubuntu run, not a run on the user's Windows computer.

Detailed contract: [annotations.md](annotations.md).

## Current scope

Audio upload, library listing, metadata display, playback, and deletion are included. Stage 03 backend annotation CRUD is now implemented in code; waveform generation and the Vue timeline editor are still pending.
