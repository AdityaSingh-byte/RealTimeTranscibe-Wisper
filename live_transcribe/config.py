from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class TranscribeConfig(BaseModel):
    model: str = Field(
        default="base",
        description="faster-whisper model size or local path",
    )
    compute_type: Literal[
        "auto",
        "int8",
        "int8_float16",
        "int8_float32",
        "int16",
        "float16",
        "float32",
    ] = Field(default="auto")
    language: Optional[str] = Field(default=None, description="Force language like 'en'")
    task: Literal["transcribe", "translate"] = Field(default="transcribe", description="Transcription task")

    # Audio capture
    source: Literal["mic", "system"] = Field(default="mic")
    device: Optional[str] = Field(
        default=None,
        description="Input device name or index. For system audio on macOS, use a loopback device like 'BlackHole 2ch'",
    )
    sample_rate: int = Field(default=16000)
    channels: int = Field(default=1)
    # Chunking
    chunk_seconds: float = Field(default=1.0, ge=0.1, description="Audio chunk size from callback")
    block_size: Optional[int] = Field(default=None, description="Frames per audio callback; defaults to sample_rate * chunk_seconds")

    # Inference timing
    window_seconds: float = Field(default=15.0, ge=1.0, description="Audio window length for inference")
    step_seconds: float = Field(default=1.0, ge=0.1, description="How often to run inference")

    # Model inference options
    vad_filter: bool = Field(default=False)
    beam_size: int = Field(default=1)
    word_timestamps: bool = Field(default=True)

    # Transport
    min_emit_interval: float = Field(default=0.1, ge=0.0, description="Throttle outbound events")


class ServerConfig(BaseModel):
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    cors: bool = Field(default=True)
