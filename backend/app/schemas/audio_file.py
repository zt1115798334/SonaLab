from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AudioFileRead(BaseModel):
    id: int
    project_id: int | None
    original_filename: str
    file_format: str
    mime_type: str
    size_bytes: int
    duration_seconds: float
    sample_rate: int | None
    channels: int | None
    bitrate: int | None
    sha256: str
    created_at: datetime
    content_url: str

    model_config = ConfigDict(from_attributes=True)
