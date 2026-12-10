# Annotation Workspace — Stage 03 UI

## Delivered in this increment

The `/annotation` route now combines the audio player, per-channel waveform preview, annotation event loading, and an editable event timeline.

### API client

`frontend/src/api/client.ts` defines:

- `AnnotationStatus`: `draft | confirmed | needs_review`.
- `AnnotationEvent`: mirrors the backend read schema, including timestamps and nullable description/confidence.
- `AnnotationPayload` and `AnnotationUpdatePayload`.
- `getAnnotations(audioFileId)`
- `createAnnotation(audioFileId, payload)`
- `updateAnnotation(annotationId, payload)`
- `deleteAnnotation(annotationId)`

The client uses the existing backend routes; no server schema or database changes are required.

### Components

- `frontend/src/views/AnnotationWorkspaceView.vue`: coordinates audio selection, waveform and event requests, playback, CRUD calls, confirmation, and user feedback.
- `frontend/src/components/AnnotationTimeline.vue`: draws the time ruler, event lanes, selection range, and playhead; supports drag-to-create, seek, edit, delete, zoom, horizontal navigation, and edge resizing.
- `frontend/src/components/AnnotationEventDialog.vue`: edits label, start/end seconds, description, confidence, and status with client-side validation.

### Interaction

1. Select an audio file. The workspace loads its waveform and annotations in parallel.
2. Drag across an empty part of the timeline to choose an event interval.
3. Or choose **新建事件** to create an event beginning near the current playhead.
4. Enter the label and exact start/end seconds in the dialog. The range must satisfy `0 <= start < end <= audio duration`.
5. Click an event to seek to its start. Use the edit or delete controls shown on hover; deletion requires confirmation.
6. Use − / ＋ to zoom from 1× to 16×. Zoom preserves the approximate horizontal center; **适应全长** resets to 1×. Use the horizontal scrollbar or Shift + wheel to pan.
7. Hover an event and drag its left or right edge to change its start or end. The workspace sends a PATCH request and only commits the returned server event after success.

### Overlap layout

The timeline uses interval partitioning for display only:

- Events are sorted by start time, then end time, then ID.
- Each event is assigned to the earliest lane whose last event ends at or before the new event's start.
- If no lane is available, a new visual lane is created.
- Events with identical or intersecting intervals therefore remain separate and are drawn on different rows.

This is not a domain-level exclusivity rule. All events remain independent records and the backend continues to allow arbitrary overlap.

## Current limitations

- Zoom levels are currently fixed at 1×, 2×, 4×, 8×, and 16×. The timeline still renders the full event set and uses horizontal scrolling; viewport-based waveform loading and virtualized event rendering are not implemented.
- Undo/redo, keyboard shortcuts, autosave, and bulk editing are not implemented.
- There is no committed frontend component-test suite yet; production build/type-check is the current automated frontend gate.
- The UI has not been manually accepted in the user's Windows environment. GitHub Actions results must be recorded separately from local verification.

## Manual acceptance checklist

- [ ] Select a WAV/MP3/FLAC asset and verify waveform, player, and saved events load.
- [ ] Drag a range and create an event; refresh the page and verify it remains.
- [ ] Create two events with exactly the same interval and verify both appear on separate lanes.
- [ ] Create partially overlapping events and verify neither is hidden or merged.
- [ ] Edit label, exact start/end, description, confidence, and status.
- [ ] Reject an empty label, negative start, end <= start, and end beyond duration.
- [ ] Seek by clicking an event and by clicking the waveform.
- [ ] Zoom to 2×/4×, pan horizontally, then reset to full length.
- [ ] Drag the left and right event edges; verify persisted times after refresh.
- [ ] Attempt to resize beyond the audio boundaries or collapse the interval; verify the interval remains valid.
- [ ] Delete an event and verify the confirmation and persisted result.
- [ ] Switch audio files and verify no events from the previous audio remain visible.
