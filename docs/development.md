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

## Current scope

Audio upload, library listing, metadata display, playback, and deletion are included. Waveform rendering and overlapping annotation editing are Stage 03.
