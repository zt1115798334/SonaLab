# Annotation Events — Stage 03 Backend Foundation

## Scope of this increment

This increment establishes the backend data contract for independent, overlapping sound-event annotations. It does not yet deliver waveform rendering or the Vue timeline editor.

## Domain rules

- An annotation is one independent event attached to one audio file.
- Multiple annotations may have identical or intersecting start/end times.
- The database intentionally has no exclusion constraint, uniqueness rule, or overlap rejection logic.
- An event interval uses seconds relative to the beginning of its audio file.
- start_seconds must be finite and greater than or equal to zero.
- end_seconds must be finite, greater than start_seconds, and no greater than the audio duration.
- confidence is optional and, when present, is in the inclusive range 0.0–1.0.
- status is one of draft, confirmed, needs_review.
- label is currently a required free-text value. A reusable label catalog is planned for Stage 04.
- Original audio remains unchanged.

## Data model

Table: annotation_events

| Field | Type / rule | Meaning |
|---|---|---|
| id | integer primary key | Event identifier |
| audio_file_id | FK to audio_files.id, indexed | Parent audio asset |
| label | string, max 120 | Event label |
| start_seconds | float, >= 0 | Inclusive event start position |
| end_seconds | float, > start_seconds | Event end position |
| description | nullable text | Optional notes |
| confidence | nullable float, 0–1 | Optional confidence |
| status | string | draft / confirmed / needs_review |
| created_at | datetime | Creation time |
| updated_at | datetime | Last update time |

An index covers audio_file_id, start_seconds, and end_seconds to support ordered event retrieval. Check constraints protect basic numeric invariants. None of these constraints prevent overlap.

## API

All endpoints are under /api/v1.

### List events for an audio file

GET /audio-files/{audio_file_id}/annotations

Returns an array ordered by start_seconds, end_seconds, then id.

### Create an event

POST /audio-files/{audio_file_id}/annotations

JSON example:

    {
      "label": "婴儿哭声",
      "start_seconds": 2.4,
      "end_seconds": 8.1,
      "description": "持续哭声",
      "confidence": 0.96,
      "status": "confirmed"
    }

Returns HTTP 201 and the created event.

### Update an event

PATCH /annotations/{annotation_id}

Only supplied fields are changed. The resulting interval is validated against the original audio duration. Empty patches and null values for required fields are rejected.

### Delete an event

DELETE /annotations/{annotation_id}

Returns HTTP 204.

## Error behavior

- 404: audio file or annotation does not exist.
- 422: invalid interval, end time beyond audio duration, invalid confidence/status/label, empty patch, or invalid request body.
- 201: event successfully created.
- 200: event list or update succeeded.
- 204: event deleted.

## Database initialization and existing data

The application currently uses SQLAlchemy Base.metadata.create_all during startup. Adding the annotation_events table does not require deleting or recreating the existing SQLite database; create_all creates missing tables and leaves existing tables intact. A formal migration tool has not yet been introduced. If future work changes existing columns or constraints, add a migration strategy rather than resetting user data.

## Automated tests

Development dependencies are in backend/requirements-dev.txt.

From the backend directory, install and run:

    python -m pip install -r requirements-dev.txt
    python -m pytest

The API tests use an isolated in-memory SQLite database and cover:
- two events with exactly the same interval can both be created and listed;
- invalid and out-of-audio intervals are rejected;
- event update and deletion work.

GitHub Actions executed these tests successfully on Python 3.14.8: 3 passed, 1 Starlette deprecation warning (run #4, ID 48488880008). The user's Windows environment has not yet been tested. The warning does not indicate a test failure; review the TestClient/httpx2 migration in a later maintenance pass.

## Not included yet

- Waveform peak generation or waveform endpoint.
- Waveform/timeline UI.
- Drag-to-create or drag-to-resize interactions.
- Autosave, undo, and redo.
- Reusable label catalog.
- Annotation history/audit log.
- Dataset export.

These remain planned work, not delivered functionality.
\n\n## Frontend integration\n\nThe Vue client mirrors `AnnotationEventRead` and calls the existing list/create/update/delete routes. No backend schema or database migration was needed for the timeline UI. The timeline uses multiple visual lanes for overlapping intervals; lane placement does not impose a business constraint. See [annotation-workspace.md](annotation-workspace.md).\n