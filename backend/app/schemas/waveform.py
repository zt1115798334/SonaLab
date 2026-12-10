from pydantic import BaseModel, ConfigDict, Field


class WaveformChannel(BaseModel):
    channel: int = Field(ge=0)
    min: list[float]
    max: list[float]


class WaveformRead(BaseModel):
    audio_file_id: int
    sample_rate: int
    channels: int
    frame_count: int
    duration_seconds: float
    points_per_channel: int
    channels_data: list[WaveformChannel]

    model_config = ConfigDict(extra="forbid")
