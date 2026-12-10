from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AnnotationEvent(Base):
    """One independently stored sound event; time overlap is intentionally allowed."""

    __tablename__ = "annotation_events"
    __table_args__ = (
        CheckConstraint("start_seconds >= 0", name="ck_annotation_start_nonnegative"),
        CheckConstraint("end_seconds > start_seconds", name="ck_annotation_end_after_start"),
        CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
            name="ck_annotation_confidence_range",
        ),
        Index("ix_annotation_audio_time", "audio_file_id", "start_seconds", "end_seconds"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    audio_file_id: Mapped[int] = mapped_column(
        ForeignKey("audio_files.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    start_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    end_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
