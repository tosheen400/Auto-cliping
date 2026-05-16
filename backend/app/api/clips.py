from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from ..config import get_settings
from ..models import Clip
from ..store import find_clip

router = APIRouter()


@router.get("/jobs/{job_id}/clips/{clip_id}", response_model=Clip)
def get_clip(job_id: str, clip_id: str) -> Clip:
    res = find_clip(job_id, clip_id)
    if not res:
        raise HTTPException(404, "Clip not found")
    _, clip, _ = res
    return clip


@router.get("/jobs/{job_id}/clips/{clip_id}/download")
def download_clip(job_id: str, clip_id: str):
    settings = get_settings()
    res = find_clip(job_id, clip_id)
    if not res:
        raise HTTPException(404, "Clip not found")
    _, clip, _ = res
    rel = clip.rendered_path or clip.raw_path
    if not rel:
        raise HTTPException(409, "Clip is not rendered yet")
    path = (settings.storage_dir / rel).resolve()
    if not path.exists():
        raise HTTPException(404, "Clip file missing on disk")
    filename = f"{clip.title or clip.id}.mp4".replace("/", "_")
    return FileResponse(path, filename=filename, media_type="video/mp4")
