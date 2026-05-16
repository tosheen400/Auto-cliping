from __future__ import annotations

import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, File, HTTPException, UploadFile

from ..config import get_settings
from ..models import Job, JobStatus, UploadResponse
from ..store import save_job
from ..workers import run_pipeline

router = APIRouter()

ALLOWED_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}


@router.post("/upload", response_model=UploadResponse)
async def upload_video(file: UploadFile = File(...)) -> UploadResponse:
    settings = get_settings()

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXT:
        raise HTTPException(400, f"Unsupported file type: {suffix}")

    job_id = uuid.uuid4().hex[:12]
    dest_dir = settings.uploads_dir / job_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"source{suffix}"

    max_bytes = settings.max_upload_mb * 1024 * 1024
    written = 0
    async with aiofiles.open(dest, "wb") as f:
        while chunk := await file.read(1024 * 1024):
            written += len(chunk)
            if written > max_bytes:
                await f.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(413, "File exceeds max upload size")
            await f.write(chunk)

    job = Job(
        id=job_id,
        status=JobStatus.PENDING,
        source_path=str(dest.relative_to(settings.storage_dir)),
        source_filename=file.filename or dest.name,
        message="Queued",
    )
    save_job(job)

    run_pipeline.delay(job_id)
    return UploadResponse(job_id=job_id)
