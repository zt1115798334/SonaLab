from pathlib import Path

from mutagen import File as MutagenFile


SUPPORTED_FORMATS = {".wav", ".mp3", ".flac"}
MIME_TYPES = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".flac": "audio/flac",
}


class AudioMetadataError(ValueError):
    pass


def validate_audio_signature(path: Path, extension: str) -> None:
    with path.open("rb") as audio_file:
        header = audio_file.read(16)

    if extension == ".wav":
        valid = len(header) >= 12 and header[:4] in (b"RIFF", b"RF64") and header[8:12] == b"WAVE"
    elif extension == ".flac":
        valid = header.startswith(b"fLaC")
    elif extension == ".mp3":
        valid = header.startswith(b"ID3") or (
            len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0
        )
    else:
        valid = False

    if not valid:
        raise AudioMetadataError("文件内容与扩展名不匹配，或不是受支持的音频文件。")


def read_audio_metadata(path: Path) -> dict[str, int | float | None]:
    try:
        audio = MutagenFile(str(path), easy=False)
        info = audio.info if audio is not None else None
        if info is None or not getattr(info, "length", None):
            raise AudioMetadataError("无法读取音频元数据，文件可能已损坏或编码不受支持。")

        duration = float(info.length)
        if duration <= 0:
            raise AudioMetadataError("音频时长无效。")

        return {
            "duration_seconds": duration,
            "sample_rate": getattr(info, "sample_rate", None),
            "channels": getattr(info, "channels", None),
            "bitrate": getattr(info, "bitrate", None),
        }
    except AudioMetadataError:
        raise
    except Exception as exc:
        raise AudioMetadataError("读取音频元数据失败。") from exc
