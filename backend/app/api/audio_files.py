import hashlib
import uuid
from pathlib import Path
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.audio_file import AudioFile
from app.models.project import Project
from app.schemas.audio_file import AudioFileRead
from app.schemas.waveform import WaveformRead
from app.services.waveform import WaveformError, clear_waveform_cache, generate_waveform
from app.services.audio_metadata import (
    MIME_TYPES,
    SUPPORTED_FORMATS,
    AudioMetadataError,
    read_audio_metadata,
    validate_audio_signature,
)

router = APIRouter(prefix="/audio-files", tags=["audio-files"])
CHUNK_SIZE = 1024 * 1024


def _to_read_model(audio_file: AudioFile) -> AudioFileRead:
    return AudioFileRead.model_validate(
        {
            "id": audio_file.id,
            "project_id": audio_file.project_id,
            "original_filename": audio_file.original_filename,
            "file_format": audio_file.file_format,
            "mime_type": audio_file.mime_type,
            "size_bytes": audio_file.size_bytes,
            "duration_seconds": audio_file.duration_seconds,
            "sample_rate": audio_file.sample_rate,
            "channels": audio_file.channels,
            "bitrate": audio_file.bitrate,
            "sha256": audio_file.sha256,
            "created_at": audio_file.created_at,
            "content_url": f"{settings.api_prefix}/audio-files/{audio_file.id}/content",
        }
    )


@router.get("", response_model=list[AudioFileRead])
def list_audio_files(
    q: str | None = Query(default=None, max_length=255),
    project_id: int | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    statement = select(AudioFile).order_by(AudioFile.created_at.desc()).limit(limit).offset(offset)
    if q and q.strip():
        statement = statement.where(AudioFile.original_filename.ilike(f"%{q.strip()}%"))
    if project_id is not None:
        statement = statement.where(AudioFile.project_id == project_id)
    return [_to_read_model(item) for item in db.scalars(statement).all()]


@router.post("", response_model=AudioFileRead, status_code=status.HTTP_201_CREATED)
async def upload_audio_file(
    file: UploadFile = File(...),
    project_id: int | None = None,
    db: Session = Depends(get_db),
):
    original_filename = (file.filename or "audio").replace("\\", "/").split("/")[-1].strip()
    if not original_filename:
        raise HTTPException(status_code=400, detail="文件名不能为空。")

    extension = Path(original_filename).suffix.lower()
    if extension not in SUPPORTED_FORMATS:
        raise HTTPException(status_code=415, detail="目前仅支持 WAV、MP3 和 FLAC 格式。")

    if project_id is not None and db.get(Project, project_id) is None:
        raise HTTPException(status_code=404, detail="指定项目不存在。")

    storage_key = f"{uuid.uuid4().hex}{extension}"
    raw_directory = settings.storage_root / "raw"
    raw_directory.mkdir(parents=True, exist_ok=True)
    destination = raw_directory / storage_key
    max_bytes = settings.max_audio_file_size_mb * 1024 * 1024
    size_bytes = 0
    digest = hashlib.sha256()

    try:
        with destination.open("wb") as output:
            while chunk := await file.read(CHUNK_SIZE):
                size_bytes += len(chunk)
                if size_bytes > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"文件超过 {settings.max_audio_file_size_mb} MB 上传限制。",
                    )
                digest.update(chunk)
                output.write(chunk)

        if size_bytes == 0:
            raise HTTPException(status_code=400, detail="不能上传空文件。")

        validate_audio_signature(destination, extension)
        metadata = read_audio_metadata(destination)

        audio_file = AudioFile(
            project_id=project_id,
            original_filename=original_filename[:255],
            storage_key=storage_key,
            file_format=extension.removeprefix("."),
            mime_type=MIME_TYPES[extension],
            size_bytes=size_bytes,
            sha256=digest.hexdigest(),
            **metadata,
        )
        db.add(audio_file)
        db.commit()
        db.refresh(audio_file)
        return _to_read_model(audio_file)
    except AudioMetadataError as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        destination.unlink(missing_ok=True)
        raise
    except Exception:
        destination.unlink(missing_ok=True)
        db.rollback()
        raise
    finally:
        await file.close()


@router.get("/{audio_file_id}/content")
def get_audio_content(audio_file_id: int, db: Session = Depends(get_db)):
    audio_file = db.get(AudioFile, audio_file_id)
    if audio_file is None:
        raise HTTPException(status_code=404, detail="音频文件不存在。")

    path = settings.storage_root / "raw" / audio_file.storage_key
    if not path.is_file():
        raise HTTPException(status_code=404, detail="音频文件实体不存在，可能已被移动。")

    safe_filename = quote(audio_file.original_filename)
    return FileResponse(
        path,
        media_type=audio_file.mime_type,
        headers={"Content-Disposition": f"inline; filename*=UTF-8''{safe_filename}"},
    )


@router.get("/{audio_file_id}/waveform", response_model=WaveformRead)
def get_audio_waveform(
    audio_file_id: int,
    points: int = Query(default=2000, ge=64, le=12000),
    db: Session = Depends(get_db),
):
    audio_file = db.get(AudioFile, audio_file_id)
    if audio_file is None:
        raise HTTPException(status_code=404, detail="音频文件不存在。")

    audio_path = settings.storage_root / "raw" / audio_file.storage_key
    if not audio_path.is_file():
        raise HTTPException(status_code=404, detail="音频文件实体不存在，可能已被移动。")

    try:
        waveform = generate_waveform(
            audio_path=audio_path,
            cache_directory=settings.storage_root / "processed" / "waveforms",
            storage_key=audio_file.storage_key,
            points=points,
        )
    except WaveformError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return {"audio_file_id": audio_file.id, **waveform}


@router.delete("/{audio_file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_audio_file(audio_file_id: int, db: Session = Depends(get_db)):
    audio_file = db.get(AudioFile, audio_file_id)
    if audio_file is None:
        raise HTTPException(status_code=404, detail="音频文件不存在。")

    path = settings.storage_root / "raw" / audio_file.storage_key
    db.delete(audio_file)
    db.commit()
    clear_waveform_cache(
        settings.storage_root / "processed" / "waveforms",
        audio_file.storage_key,
    )
    path.unlink(missing_ok=True)
