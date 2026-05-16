from fastapi import APIRouter, HTTPException

from ..models import Job
from ..store import list_jobs, load_job

router = APIRouter()


@router.get("/jobs", response_model=list[Job])
def get_jobs() -> list[Job]:
    return list_jobs()


@router.get("/jobs/{job_id}", response_model=Job)
def get_job(job_id: str) -> Job:
    job = load_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job
