# SonaLab Architecture — Stage 01

## Product boundary

SonaLab is a single-user, local-first audio annotation and dataset management application. It is not restricted to a particular sound category or model-training use case.

## Runtime topology

- **Frontend:** Vue 3, TypeScript, Vite, Element Plus.
- **Backend:** FastAPI, Pydantic Settings, SQLAlchemy 2.x.
- **Database:** SQLite for the initial local deployment.
- **Files:** local storage directories; binary audio assets are never stored in Git.
- **Container deployment:** Docker Compose with persistent named volumes.
- **Windows development:** PowerShell scripts run the frontend and backend independently.

## API boundaries

The API is versioned under `/api/v1`. System health is exposed at `/health`. Project CRUD begins with project listing and creation. Feature modules should be added as separate routers and service layers rather than accumulating logic in `main.py`.

## Data design constraints

Annotations will be modeled as independent time intervals. The database must not enforce exclusive occupancy of a time interval: two or more annotations may overlap, including annotations with different labels or tracks.

## Planned storage layout

```text
storage/
  raw/        # original uploaded audio
  processed/  # derived audio and previews
  datasets/   # dataset manifests and generated splits
  exports/    # user-requested export bundles
```

The runtime directories are created as needed and excluded from version control.

## Evolution

SQLite is sufficient for the initial single-user deployment. Keep persistence behind SQLAlchemy and avoid SQLite-specific business logic so a later PostgreSQL migration remains practical. AI inference and training belong behind separate service interfaces and are not part of Stage 01.


## Annotation event persistence — Stage 03

Annotation events are stored as independent rows in annotation_events and reference audio_files.id. Each event has its own label, start_seconds, end_seconds, optional description/confidence, and review status.

The persistence model intentionally permits overlapping intervals, including identical intervals. There is no unique or exclusion constraint on time ranges. The API validates each event independently against the parent audio duration.

The current label is free text. A reusable label catalog is deferred to Stage 04. The current status values are draft, confirmed, and needs_review.

See [annotations.md](annotations.md) for the request/response contract, endpoint list, validation rules, and test instructions.
