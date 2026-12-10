import numpy as np
import soundfile as sf

from app.services.waveform import generate_waveform


def test_generates_per_channel_min_max_peaks_for_stereo_wav(tmp_path):
    audio_path = tmp_path / "stereo.wav"
    cache_dir = tmp_path / "cache"
    samples = np.array(
        [
            [-1.0, 0.25],
            [-0.5, 0.5],
            [0.25, -0.75],
            [1.0, 1.0],
        ],
        dtype=np.float32,
    )
    sf.write(audio_path, samples, 8, subtype="FLOAT")

    result = generate_waveform(audio_path, cache_dir, "stereo.wav", points=2)

    assert result["sample_rate"] == 8
    assert result["channels"] == 2
    assert result["frame_count"] == 4
    assert result["duration_seconds"] == 0.5
    assert result["points_per_channel"] == 2
    assert result["channels_data"][0]["min"] == [-1.0, 0.25]
    assert result["channels_data"][0]["max"] == [-0.5, 1.0]
    assert result["channels_data"][1]["min"] == [0.25, -0.75]
    assert result["channels_data"][1]["max"] == [0.5, 1.0]


def test_reads_flac_and_caps_points_to_frame_count(tmp_path):
    audio_path = tmp_path / "short.flac"
    sf.write(audio_path, np.array([0.0, -0.25, 0.75], dtype=np.float32), 8000)

    result = generate_waveform(audio_path, tmp_path / "cache", "short.flac", points=64)

    assert result["channels"] == 1
    assert result["frame_count"] == 3
    assert result["points_per_channel"] == 3
    assert result["channels_data"][0]["min"] == [0.0, -0.25, 0.75]
    assert result["channels_data"][0]["max"] == [0.0, -0.25, 0.75]


def test_uses_cached_peaks_for_same_audio_and_resolution(tmp_path):
    audio_path = tmp_path / "cached.wav"
    sf.write(audio_path, np.array([0.1, -0.2, 0.3, -0.4], dtype=np.float32), 8000)
    cache_dir = tmp_path / "cache"

    first = generate_waveform(audio_path, cache_dir, "cached.wav", points=2)
    audio_path.write_bytes(b"not audio")
    second = generate_waveform(audio_path, cache_dir, "cached.wav", points=2)

    assert second == first
