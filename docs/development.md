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

The tests use an isolated in-memory SQLite database. They cover two annotations with identical time intervals, invalid/out-of-duration intervals, update, and delete. GitHub Actions workflow .github/workflows/backend-tests.yml runs this suite on Python 3.14.8 for pushes and pull requests. Latest confirmed run: run #18 (ID 48490892058), success, 6 passed and 1 Starlette deprecation warning. This run also verified NumPy and SoundFile installation on Python 3.14.8. This was a GitHub-hosted Ubuntu run, not a run on the user's Windows computer.

Detailed contract: [annotations.md](annotations.md).

## Current scope

Audio upload, library listing, metadata display, playback, and deletion are included. Stage 03 backend annotation CRUD and waveform generation are implemented. The Vue annotation workspace now has audio selection, waveform rendering, playback, playhead synchronization, click-to-seek, annotation event loading, drag-to-create, exact-time create/edit, confirmed deletion, timeline zoom (1×–16×), horizontal pan, and drag-to-resize event edges. Undo/redo, autosave, keyboard shortcuts, viewport-based waveform loading, and virtualization remain pending.


## Waveform API — Stage 03 increment

Endpoint:

- `GET /api/v1/audio-files/{audio_file_id}/waveform?points=2000`
- `points` defaults to 2000 and is limited to 64–12000.
- The response includes sample rate, channel count, decoded frame count, duration, effective point count, and per-channel min/max arrays.
- Each bucket preserves the minimum and maximum sample amplitude so narrow transients are not lost by averaging.
- Decoding is chunked; generated peaks are cached under `storage/processed/waveforms/`. The cache is removed when its audio asset is deleted.
- NumPy and SoundFile are backend runtime dependencies. WAV and FLAC are covered by generated-sample tests. MP3 decoder compatibility, very long recordings, and Windows execution remain to be verified.

Run backend tests:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

See [waveform.md](waveform.md) for the response contract and implementation limitations.


## Frontend annotation workspace

Route: `/annotation`.

- Select an uploaded audio file from the audio library.
- Fetch waveform peaks from `GET /api/v1/audio-files/{id}/waveform?points=2000`.
- Render per-channel min/max peaks in SVG.
- Play original audio using the browser audio element and the existing content endpoint.
- Synchronize the playhead from the audio element's playback time.
- Click the waveform to seek to the corresponding time.

No waveform JavaScript package is added. The view uses Vue, SVG, and Element Plus. Event display is split into `AnnotationTimeline.vue`; the editor is `AnnotationEventDialog.vue`. Events are laid out into separate visual lanes with interval partitioning, while backend records remain independently overlapping.

Frontend quality check:

```powershell
cd frontend
npm install
npm run build
```

The repository currently has no committed package-lock.json, so use `npm install` rather than `npm ci`. GitHub Actions Frontend build run #3 (ID 48494327270) completed successfully on Node.js 22, including `vue-tsc -b` and `vite build`. The first run found missing Node type definitions in vite.config.ts; adding `@types/node` fixed the issue. This is a GitHub-hosted runner result, not a Windows local verification.
\n\nSee [annotation-workspace.md](annotation-workspace.md) for the UI component boundaries, interaction rules, overlap layout algorithm, current limitations, and manual acceptance checklist.\n

### Latest annotation workspace CI verification (2026-12-10)

- Frontend build run #8 (ID `48496325592`) passed on Node.js 22 for annotation workspace commit `1da8a3e9e2b490b395ca118789c0a15afc104a17`; dependency installation, `vue-tsc -b`, and `vite build` completed successfully.
- Backend tests run #38 (ID `48496325561`) passed for the same code commit.
- Backend tests run #43 (ID `48496597467`) passed for the subsequent documentation commit.
- These are GitHub-hosted runner checks, not Windows local browser or Docker acceptance.


### Timeline navigation and edge editing

`AnnotationTimeline.vue` provides fixed zoom levels (1×, 2×, 4×, 8×, 16×), horizontal scrolling, Shift + wheel panning, and a fit-to-full-duration reset. Dragging an event's left/right edge emits a proposed interval; `AnnotationWorkspaceView.vue` persists it with the existing annotation PATCH endpoint. The event is updated locally only after the API returns successfully. Edge editing preserves a positive minimum interval and stays within the audio duration. See [annotation-workspace.md](annotation-workspace.md).


### Timeline zoom/resize CI verification (2026-12-10)

For code commit `191d0bea9de5e390228ec5d2c124b0c4f2ff53d0`:
- Frontend build run #10 (ID `48498105719`) passed, including dependency installation and TypeScript check/production build.
- Backend tests run #47 (ID `48498105731`) passed, including dependency installation and pytest.
- These GitHub-hosted runner checks do not replace manual Windows browser interaction or Docker acceptance.
