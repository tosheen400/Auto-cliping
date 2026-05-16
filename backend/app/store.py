"""Simple JSON-file backed job store.

Production should swap this for Postgres + S3. This keeps the scaffold
dependency-light while exposing the right interface.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Optional

from .config import get_settings
from .models import Clip, Job

_lock = threading.Lock()


def _job_path(job_id: str) -> Path:
    return get_settings().jobs_dir / f"{job_id}.json"


def save_job(job: Job) -> None:
    with _lock:
        path = _job_path(job.id)
        path.write_text(job.model_dump_json(indent=2))


def load_job(job_id: str) -> Optional[Job]:
    path = _job_path(job_id)
    if not path.exists():
        return None
    return Job.model_validate_json(path.read_text())


def list_jobs() -> list[Job]:
    out: list[Job] = []
    for p in sorted(get_settings().jobs_dir.glob("*.json"), reverse=True):
        try:
            out.append(Job.model_validate_json(p.read_text()))
        except Exception:
            continue
    return out


def update_job(job_id: str, **fields) -> Optional[Job]:
    job = load_job(job_id)
    if job is None:
        return None
    data = job.model_dump()
    data.update(fields)
    new_job = Job.model_validate(data)
    save_job(new_job)
    return new_job


def find_clip(job_id: str, clip_id: str) -> Optional[tuple[Job, Clip, int]]:
    job = load_job(job_id)
    if job is None:
        return None
    for i, c in enumerate(job.clips):
        if c.id == clip_id:
            return job, c, i
    return None


def replace_clip(job_id: str, clip_id: str, new_clip: Clip) -> Optional[Job]:
    res = find_clip(job_id, clip_id)
    if res is None:
        return None
    job, _, idx = res
    job.clips[idx] = new_clip
    save_job(job)
    return job
