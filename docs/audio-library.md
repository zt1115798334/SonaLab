# Audio Library — Stage 02

## Supported formats

The first audio-library milestone accepts WAV, MP3, and FLAC files. Upload validation checks the extension and basic file signature, then parses duration and available stream metadata with Mutagen.

## Upload constraints

- Default maximum file size: 500 MB (configurable with `SONALAB_MAX_AUDIO_FILE_SIZE_MB`).
- Files are streamed to disk in 1 MiB chunks; the complete upload is not held in memory.
- The server generates a UUID storage key. The original filename is metadata only and is never used as a filesystem path.
- SHA-256 is calculated while writing the file.
- Empty, malformed, unsupported, and extension/signature-mismatched files are rejected.

## Storage

Original uploads are stored under `storage/raw/`. The database stores metadata and the generated storage key, not the binary data. Runtime storage is excluded from Git.

## API

- `GET /api/v1/audio-files` — list files; optional `q`, `project_id`, `limit`, and `offset`.
- `POST /api/v1/audio-files` — multipart upload with `file` and optional `project_id`.
- `GET /api/v1/audio-files/{id}/content` — stream the original file.
- `DELETE /api/v1/audio-files/{id}` — remove metadata and the stored original.

The API response includes duration, sample rate, channel count, bitrate when available, file size, SHA-256, and a content URL.
