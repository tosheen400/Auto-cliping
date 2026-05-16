"""Glues the pipeline together. Called from the Celery worker."""
from __future__ import annotations

import logging
import uuid
from pathlib import Path

from ..config import get_settings
from ..models import CaptionStyle, Clip, Job, JobStatus, Word
from ..store import find_clip, load_job, replace_clip, save_job
from . import clipper, hooks, moments, subtitles, transcribe

log = logging.getLogger(__name__)


def _set(job: Job, **fields) -> Job:
    for k, v in fields.items():
        setattr(job, k, v)
    save_job(job)
    return job


def _words_in_range(job: Job, start: float, end: float) -> list[Word]:
    if not job.transcript:
        return []
    out: list[Word] = []
    for seg in job.transcript.segments:
        if seg.end < start or seg.start > end:
            continue
        for w in seg.words:
            if w.end < start or w.start > end:
                continue
            out.append(w)
    return out


def run(job_id: str) -> None:
    settings = get_settings()
    job = load_job(job_id)
    if job is None:
        log.error("Job %s not found", job_id)
        return

    try:
        source = settings.storage_dir / job.source_path
        _set(job, status=JobStatus.TRANSCRIBING, progress=0.05, message="Transcribing audio")

        transcript = transcribe.transcribe(source)
        duration = transcript.duration or clipper.probe_duration(source)
        _set(
            job,
            transcript=transcript,
            duration=duration,
            status=JobStatus.DETECTING,
            progress=0.45,
            message="Detecting moments",
        )

        candidates = moments.detect(transcript)
        if not candidates:
            _set(job, status=JobStatus.FAILED, error="No moments detected", progress=1.0)
            return

        _set(job, status=JobStatus.GENERATING_HOOKS, progress=0.55, message="Generating hooks")

        clips: list[Clip] = []
        for i, m in enumerate(candidates):
            clip = Clip(
                id=uuid.uuid4().hex[:10],
                job_id=job.id,
                index=i,
                start=m.start,
                end=m.end,
                score=m.score,
                aspect="9:16",
                caption_style=CaptionStyle(),
                words=_words_in_range(job, m.start, m.end),
            )
            hooks.attach(clip, m)
            clips.append(clip)

        _set(job, clips=clips, status=JobStatus.CLIPPING, progress=0.65, message="Cutting clips")

        for i, clip in enumerate(clips):
            _render_clip(job, clip)
            job = load_job(job.id) or job
            job.progress = 0.65 + 0.34 * ((i + 1) / len(clips))
            job.message = f"Rendered clip {i + 1}/{len(clips)}"
            save_job(job)

        _set(job, status=JobStatus.DONE, progress=1.0, message="Done")
    except Exception as e:  # noqa: BLE001
        log.exception("Pipeline failed for job %s", job_id)
        j = load_job(job_id)
        if j:
            _set(j, status=JobStatus.FAILED, error=str(e), progress=1.0)


def rerender(job_id: str, clip_id: str) -> None:
    res = find_clip(job_id, clip_id)
    if not res:
        return
    job, clip, _ = res
    # Refresh words from transcript in case start/end changed
    clip.words = _words_in_range(job, clip.start, clip.end) or clip.words
    _render_clip(job, clip)


def _render_clip(job: Job, clip: Clip) -> None:
    settings = get_settings()
    source = settings.storage_dir / job.source_path
    out_dir = settings.clips_dir / job.id / clip.id
    out_dir.mkdir(parents=True, exist_ok=True)

    raw = out_dir / "raw.mp4"
    clipper.cut_clip(source, raw, clip.start, clip.end, aspect=clip.aspect)
    clip.raw_path = str(raw.relative_to(settings.storage_dir))

    rendered = raw
    if clip.words:
        ass = out_dir / "captions.ass"
        play_w, play_h = clipper.ASPECT_DIMS[clip.aspect]
        subtitles.render_ass(
            clip.words,
            ass,
            clip.caption_style,
            play_w=play_w,
            play_h=play_h,
            time_offset=clip.start,
        )
        rendered = out_dir / "rendered.mp4"
        clipper.burn_subtitles(raw, ass, rendered)

    clip.rendered_path = str(rendered.relative_to(settings.storage_dir))

    thumb = out_dir / "thumb.jpg"
    try:
        clipper.thumbnail(rendered, thumb, t=min(1.0, max(0.0, (clip.end - clip.start) / 2)))
        clip.thumbnail_path = str(thumb.relative_to(settings.storage_dir))
    except Exception as e:  # noqa: BLE001
        log.warning("Thumbnail failed: %s", e)

    replace_clip(job.id, clip.id, clip)
