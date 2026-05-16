from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    PENDING = "pending"
    TRANSCRIBING = "transcribing"
    DETECTING = "detecting"
    GENERATING_HOOKS = "generating_hooks"
    CLIPPING = "clipping"
    DONE = "done"
    FAILED = "failed"


class Word(BaseModel):
    start: float
    end: float
    text: str


class TranscriptSegment(BaseModel):
    start: float
    end: float
    text: str
    words: list[Word] = Field(default_factory=list)


class Transcript(BaseModel):
    language: str = "en"
    duration: float = 0.0
    segments: list[TranscriptSegment] = Field(default_factory=list)


class Moment(BaseModel):
    """A candidate highlight inside the source video."""
    start: float
    end: float
    score: float = 0.0
    reason: str = ""
    text: str = ""


class CaptionStyle(BaseModel):
    font: str = "DejaVu Sans"
    font_size: int = 64
    primary_color: str = "&H00FFFFFF"   # white (ASS BGR)
    outline_color: str = "&H00000000"   # black
    highlight_color: str = "&H0000FFFF" # yellow for active word
    outline: int = 3
    shadow: int = 0
    alignment: int = 2  # bottom-center
    margin_v: int = 120


class Clip(BaseModel):
    id: str
    job_id: str
    index: int
    start: float
    end: float
    title: str = ""
    hook: str = ""
    score: float = 0.0
    aspect: Literal["9:16", "1:1", "16:9"] = "9:16"
    caption_style: CaptionStyle = Field(default_factory=CaptionStyle)
    words: list[Word] = Field(default_factory=list)

    # Output paths (relative to storage_dir)
    raw_path: Optional[str] = None       # cut, no captions
    rendered_path: Optional[str] = None  # cut + captions
    thumbnail_path: Optional[str] = None


class Job(BaseModel):
    id: str
    status: JobStatus = JobStatus.PENDING
    progress: float = 0.0
    message: str = ""
    source_path: str = ""
    source_filename: str = ""
    duration: float = 0.0
    transcript: Optional[Transcript] = None
    clips: list[Clip] = Field(default_factory=list)
    error: Optional[str] = None


class UploadResponse(BaseModel):
    job_id: str


class EditClipRequest(BaseModel):
    start: Optional[float] = None
    end: Optional[float] = None
    title: Optional[str] = None
    hook: Optional[str] = None
    aspect: Optional[Literal["9:16", "1:1", "16:9"]] = None
    caption_style: Optional[CaptionStyle] = None
    words: Optional[list[Word]] = None
    rerender: bool = True
