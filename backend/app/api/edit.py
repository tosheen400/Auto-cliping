from fastapi import APIRouter, HTTPException

from ..models import Clip, EditClipRequest, Job
from ..store import find_clip, replace_clip
from ..workers import rerender_clip

router = APIRouter()


@router.post("/jobs/{job_id}/clips/{clip_id}/edit", response_model=Clip)
def edit_clip(job_id: str, clip_id: str, req: EditClipRequest) -> Clip:
    res = find_clip(job_id, clip_id)
    if not res:
        raise HTTPException(404, "Clip not found")
    _, clip, _ = res

    data = clip.model_dump()
    update = req.model_dump(exclude_unset=True, exclude={"rerender"})
    data.update(update)
    new_clip = Clip.model_validate(data)

    job = replace_clip(job_id, clip_id, new_clip)
    if job is None:
        raise HTTPException(404, "Job not found")

    if req.rerender:
        rerender_clip.delay(job_id, clip_id)

    return new_clip


@router.post("/jobs/{job_id}/clips/{clip_id}/rerender", response_model=Clip)
def rerender(job_id: str, clip_id: str) -> Clip:
    res = find_clip(job_id, clip_id)
    if not res:
        raise HTTPException(404, "Clip not found")
    _, clip, _ = res
    rerender_clip.delay(job_id, clip_id)
    return clip
