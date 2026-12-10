from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.annotation_event import AnnotationEvent
from app.models.audio_file import AudioFile
from app.schemas.annotation_event import (
    AnnotationEventCreate,
    AnnotationEventRead,
    AnnotationEventUpdate,
)

router = APIRouter(tags=["annotations"])


def _get_audio_or_404(audio_file_id: int, db: Session) -> AudioFile:
    audio_file = db.get(AudioFile, audio_file_id)
    if audio_file is None:
        raise HTTPException(status_code=404, detail="音频文件不存在。")
    return audio_file


def _validate_event_bounds(start_seconds: float, end_seconds: float, duration: float) -> None:
    if start_seconds < 0:
        raise HTTPException(status_code=422, detail="开始时间不能小于 0。")
    if end_seconds <= start_seconds:
        raise HTTPException(status_code=422, detail="结束时间必须大于开始时间。")
    if end_seconds > duration:
        raise HTTPException(status_code=422, detail="标注结束时间不能超过音频总时长。")


@router.get(
    "/audio-files/{audio_file_id}/annotations",
    response_model=list[AnnotationEventRead],
)
def list_annotations(audio_file_id: int, db: Session = Depends(get_db)):
    _get_audio_or_404(audio_file_id, db)
    statement = (
        select(AnnotationEvent)
        .where(AnnotationEvent.audio_file_id == audio_file_id)
        .order_by(AnnotationEvent.start_seconds, AnnotationEvent.end_seconds, AnnotationEvent.id)
    )
    return db.scalars(statement).all()


@router.post(
    "/audio-files/{audio_file_id}/annotations",
    response_model=AnnotationEventRead,
    status_code=status.HTTP_201_CREATED,
)
def create_annotation(
    audio_file_id: int,
    payload: AnnotationEventCreate,
    db: Session = Depends(get_db),
):
    audio_file = _get_audio_or_404(audio_file_id, db)
    _validate_event_bounds(payload.start_seconds, payload.end_seconds, audio_file.duration_seconds)

    annotation = AnnotationEvent(audio_file_id=audio_file_id, **payload.model_dump())
    db.add(annotation)
    db.commit()
    db.refresh(annotation)
    return annotation


@router.patch("/annotations/{annotation_id}", response_model=AnnotationEventRead)
def update_annotation(
    annotation_id: int,
    payload: AnnotationEventUpdate,
    db: Session = Depends(get_db),
):
    annotation = db.get(AnnotationEvent, annotation_id)
    if annotation is None:
        raise HTTPException(status_code=404, detail="标注事件不存在。")

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="至少提供一个需要修改的字段。")

    start_seconds = changes.get("start_seconds", annotation.start_seconds)
    end_seconds = changes.get("end_seconds", annotation.end_seconds)
    audio_file = _get_audio_or_404(annotation.audio_file_id, db)
    _validate_event_bounds(start_seconds, end_seconds, audio_file.duration_seconds)

    for field, value in changes.items():
        setattr(annotation, field, value)

    db.commit()
    db.refresh(annotation)
    return annotation


@router.delete("/annotations/{annotation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_annotation(annotation_id: int, db: Session = Depends(get_db)):
    annotation = db.get(AnnotationEvent, annotation_id)
    if annotation is None:
        raise HTTPException(status_code=404, detail="标注事件不存在。")
    db.delete(annotation)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
