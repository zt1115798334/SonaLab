from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import soundfile as sf


WAVEFORM_CACHE_VERSION = 1
READ_CHUNK_FRAMES = 262_144


class WaveformError(ValueError):
    """Raised when an audio file cannot be decoded for waveform generation."""


def _cache_path(cache_directory: Path, storage_key: str, points: int) -> Path:
    return cache_directory / f"{storage_key}.v{WAVEFORM_CACHE_VERSION}.{points}.json"


def generate_waveform(
    audio_path: Path,
    cache_directory: Path,
    storage_key: str,
    points: int,
) -> dict:
    """Generate per-channel min/max peaks with bounded memory use and a disk cache."""
    cache_directory.mkdir(parents=True, exist_ok=True)
    cached_path = _cache_path(cache_directory, storage_key, points)
    if cached_path.is_file():
        try:
            return json.loads(cached_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            cached_path.unlink(missing_ok=True)

    try:
        with sf.SoundFile(str(audio_path), mode="r") as audio:
            frame_count = len(audio)
            sample_rate = int(audio.samplerate)
            channel_count = int(audio.channels)
            if frame_count <= 0 or sample_rate <= 0 or channel_count <= 0:
                raise WaveformError("音频没有可用于生成波形的有效采样数据。")

            point_count = min(points, frame_count)
            min_values = np.full((point_count, channel_count), np.inf, dtype=np.float32)
            max_values = np.full((point_count, channel_count), -np.inf, dtype=np.float32)
            frame_offset = 0

            while frame_offset < frame_count:
                samples = audio.read(
                    frames=min(READ_CHUNK_FRAMES, frame_count - frame_offset),
                    dtype="float32",
                    always_2d=True,
                )
                if samples.size == 0:
                    break

                positions = np.arange(
                    frame_offset,
                    frame_offset + len(samples),
                    dtype=np.int64,
                )
                bucket_indices = (positions * point_count) // frame_count
                for channel_index in range(channel_count):
                    channel_samples = samples[:, channel_index]
                    np.minimum.at(min_values[:, channel_index], bucket_indices, channel_samples)
                    np.maximum.at(max_values[:, channel_index], bucket_indices, channel_samples)
                frame_offset += len(samples)

            if frame_offset != frame_count or not np.isfinite(min_values).all() or not np.isfinite(max_values).all():
                raise WaveformError("音频解码不完整，无法生成可靠的波形数据。")

            result = {
                "sample_rate": sample_rate,
                "channels": channel_count,
                "frame_count": frame_count,
                "duration_seconds": frame_count / sample_rate,
                "points_per_channel": point_count,
                "channels_data": [
                    {
                        "channel": channel_index,
                        "min": min_values[:, channel_index].tolist(),
                        "max": max_values[:, channel_index].tolist(),
                    }
                    for channel_index in range(channel_count)
                ],
            }
    except WaveformError:
        raise
    except (OSError, RuntimeError, ValueError) as exc:
        raise WaveformError(
            "当前音频解码器无法读取该文件的波形数据；请确认文件编码受支持且文件未损坏。"
        ) from exc

    temporary_path = cached_path.with_suffix(cached_path.suffix + ".tmp")
    try:
        temporary_path.write_text(
            json.dumps(result, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        temporary_path.replace(cached_path)
    finally:
        temporary_path.unlink(missing_ok=True)

    return result


def clear_waveform_cache(cache_directory: Path, storage_key: str) -> None:
    """Remove all cached resolutions for one stored audio asset."""
    if not cache_directory.is_dir():
        return
    for cached_path in cache_directory.glob(f"{storage_key}.v*.json"):
        cached_path.unlink(missing_ok=True)
