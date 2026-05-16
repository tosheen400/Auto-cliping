"""Transcription with word-level timestamps.

Two providers:
- "local"  -> faster-whisper (runs on CPU/GPU inside the worker container)
- "openai" -> OpenAI Whisper API (gpt-4o-transcribe / whisper-1)

Both produce the same `Transcript` shape with word-level timing, which the
subtitle and moment-detection stages rely on.
"""
from __future__ import annotations

import logging
from pathlib import Path

from ..config import get_settings
from ..models import Transcript, TranscriptSegment, Word

log = logging.getLogger(__name__)


def transcribe(media_path: Path) -> Transcript:
    settings = get_settings()
    if settings.transcription_provider == "openai" and settings.openai_api_key:
        return _transcribe_openai(media_path)
    return _transcribe_local(media_path)


def _transcribe_local(media_path: Path) -> Transcript:
    from faster_whisper import WhisperModel

    settings = get_settings()
    log.info("Loading faster-whisper model=%s", settings.whisper_model)
    model = WhisperModel(settings.whisper_model, device="auto", compute_type="auto")

    segments_iter, info = model.transcribe(
        str(media_path),
        word_timestamps=True,
        vad_filter=True,
    )

    segments: list[TranscriptSegment] = []
    duration = 0.0
    for seg in segments_iter:
        words = [
            Word(start=w.start or seg.start, end=w.end or seg.end, text=w.word.strip())
            for w in (seg.words or [])
            if w.word
        ]
        segments.append(
            TranscriptSegment(
                start=seg.start,
                end=seg.end,
                text=seg.text.strip(),
                words=words,
            )
        )
        duration = max(duration, seg.end)

    return Transcript(
        language=info.language or "en",
        duration=duration or info.duration or 0.0,
        segments=segments,
    )


def _transcribe_openai(media_path: Path) -> Transcript:
    from openai import OpenAI

    settings = get_settings()
    client = OpenAI(api_key=settings.openai_api_key)

    with open(media_path, "rb") as f:
        resp = client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="verbose_json",
            timestamp_granularities=["word", "segment"],
        )

    data = resp.model_dump() if hasattr(resp, "model_dump") else resp  # type: ignore
    raw_segments = data.get("segments", []) or []
    raw_words = data.get("words", []) or []

    # Group words into segments by their start/end overlap
    segments: list[TranscriptSegment] = []
    for s in raw_segments:
        s_start, s_end = float(s["start"]), float(s["end"])
        words = [
            Word(start=float(w["start"]), end=float(w["end"]), text=str(w.get("word", "")).strip())
            for w in raw_words
            if s_start <= float(w["start"]) <= s_end
        ]
        segments.append(
            TranscriptSegment(
                start=s_start,
                end=s_end,
                text=str(s.get("text", "")).strip(),
                words=words,
            )
        )

    return Transcript(
        language=str(data.get("language", "en")),
        duration=float(data.get("duration", 0.0)),
        segments=segments,
    )
