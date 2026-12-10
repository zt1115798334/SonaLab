# Waveform API — Stage 03

## Purpose

The waveform endpoint returns compact amplitude peaks for rendering an audio overview. It is derived data: the original file in `storage/raw/` remains unchanged.

## Endpoint

`GET /api/v1/audio-files/{audio_file_id}/waveform?points=2000`

Query parameter:

| Parameter | Default | Range | Meaning |
|---|---:|---:|---|
| points | 2000 | 64–12000 | Requested number of time buckets per channel |

The effective point count is `min(points, decoded_frame_count)`, so a short clip does not return empty buckets.

## Response shape

```json
{
  "audio_file_id": 12,
  "sample_rate": 48000,
  "channels": 2,
  "frame_count": 96000,
  "duration_seconds": 2.0,
  "points_per_channel": 2000,
  "channels_data": [
    {
      "channel": 0,
      "min": [-0.2, -0.4],
      "max": [0.3, 0.5]
    },
    {
      "channel": 1,
      "min": [-0.1, -0.3],
      "max": [0.2, 0.4]
    }
  ]
}
```

The arrays above are abbreviated for illustration; each min/max array contains exactly `points_per_channel` values. Amplitudes are decoded floating-point sample values, normally within -1.0 to 1.0.

## Algorithm and performance

- SoundFile/libSndFile decodes the source in fixed-size chunks (currently 262,144 frames per read).
- NumPy assigns decoded frames to time buckets and computes the minimum and maximum for each channel.
- Both extrema are retained; using only an average could hide short transients.
- Memory use is bounded by one decoded chunk plus the requested peak arrays, rather than the entire decoded recording.
- The first request performs decoding synchronously. A background job queue and viewport/range requests are not implemented yet.

## Cache

Cache directory: `storage/processed/waveforms/`.

Cache identity includes the audio storage key, waveform cache version, and requested point count. Writes use a temporary file followed by atomic replacement. Cache files are disposable derived artifacts, not source data. Deleting an audio asset clears all cache resolutions for that storage key.

## Errors

- 404: audio database record or stored source file does not exist.
- 422: the file cannot be decoded into a valid waveform by the installed decoder, or decoded sample data is incomplete.
- 422: points is outside the supported range (FastAPI query validation).

Mutagen metadata parsing during upload is separate from waveform decoding. A file passing upload validation does not guarantee every codec/profile can be decoded by libsndfile.

## Dependencies and verification

Runtime dependencies: NumPy and SoundFile.

Automated generated-sample tests cover:
- stereo WAV per-channel min/max values;
- FLAC decoding;
- short clips where requested points exceed frame count;
- cache reuse for the same audio key and resolution.

MP3 variants, extremely long recordings, Windows local execution, and production-scale performance have not yet been verified. Do not mark those as supported by test evidence until fixtures and CI coverage are added.
