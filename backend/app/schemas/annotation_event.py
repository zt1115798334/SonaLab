import math
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


AnnotationStatus = Literal["draft", "confirmed", "needs_review"]


class AnnotationEventCreate(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    description: str | None = Field(default=None, max_length=4000)
    confidence: float | None = Field(default=None, ge=0, le=1)
    status: AnnotationStatus = "draft"

    @field_validator("start_seconds", "end_seconds", "confidence")
    @classmethod
    def validate_finite_numbers(cls, value: float | None) -> float | None:
        if value is not None and not math.isfinite(value):
            raise ValueError("时间和置信度必须是有限数值。")
        return value

    @field_validator("label")
    @classmethod
    def normalize_label(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("标签不能为空。")
        return normalized

    @model_validator(mode="after")
    def validate_interval(self):
        if self.end_seconds <= self.start_seconds:
            raise ValueError("结束时间必须大于开始时间。")
        return self


class AnnotationEventUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=120)
    start_seconds: float | None = Field(default=None, ge=0)
    end_seconds: float | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=4000)
    confidence: float | None = Field(default=None, ge=0, le=1)
    status: AnnotationStatus | None = None

    @field_validator("start_seconds", "end_seconds", "confidence")
    @classmethod
    def validate_finite_numbers(cls, value: float | None) -> float | None:
        if value is not None and not math.isfinite(value):
            raise ValueError("时间和置信度必须是有限数值。")
        return value

    @field_validator("label")
    @classmethod
    def normalize_label(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip()
        if not normalized:
            raise ValueError("标签不能为空。")
        return normalized

    @model_validator(mode="after")
    def validate_patch_fields(self):
        non_nullable = {"label", "start_seconds", "end_seconds", "status"}
        for field in non_nullable.intersection(self.model_fields_set):
            if getattr(self, field) is None:
                raise ValueError(f"{field} 不能为 null。")
        if (
            self.start_seconds is not None
            and self.end_seconds is not None
            and self.end_seconds <= self.start_seconds
        ):
            raise ValueError("结束时间必须大于开始时间。")
        return self


class AnnotationEventRead(BaseModel):
    id: int
    audio_file_id: int
    label: str
    start_seconds: float
    end_seconds: float
    description: str | None
    confidence: float | None
    status: AnnotationStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
