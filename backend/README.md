# Backend

FastAPI + Celery service that runs the auto-clipping pipeline.

## Layout

```
app/
├── main.py            FastAPI entrypoint
├── config.py          Settings (env-driven)
├── models.py          Pydantic schemas
├── store.py           Simple JSON-file job store
├── workers.py         Celery app + tasks
├── api/
│   ├── upload.py      POST /api/upload
│   ├── jobs.py        GET  /api/jobs/{id}
│   ├── clips.py       GET  /api/clips/{id}, file serving
│   └── edit.py        POST /api/clips/{id}/edit (manual edit)
└── pipeline/
    ├── orchestrator.py   Runs the full pipeline
    ├── transcribe.py     Whisper (local or OpenAI)
    ├── moments.py        Highlight detection
    ├── hooks.py          LLM titles + hooks
    ├── subtitles.py      Word-level ASS/SRT generator
    └── clipper.py        ffmpeg cut + reframe + burn-in
```

## Run locally (without Docker)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# in two terminals:
uvicorn app.main:app --reload
celery -A app.workers.celery_app worker --loglevel=info
```

Requires `ffmpeg` and a running Redis.
