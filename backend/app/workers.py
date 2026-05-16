from celery import Celery

from .config import get_settings

settings = get_settings()

celery_app = Celery(
    "auto_clipping",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    worker_max_tasks_per_child=20,
)


@celery_app.task(name="pipeline.run")
def run_pipeline(job_id: str) -> str:
    """Entrypoint for the worker. Imported lazily to keep worker startup fast."""
    from .pipeline.orchestrator import run

    run(job_id)
    return job_id


@celery_app.task(name="pipeline.rerender_clip")
def rerender_clip(job_id: str, clip_id: str) -> str:
    from .pipeline.orchestrator import rerender

    rerender(job_id, clip_id)
    return clip_id
