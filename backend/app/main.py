from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api import clips, edit, jobs, upload
from .config import get_settings

settings = get_settings()

app = FastAPI(title="Auto-Clipping API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(jobs.router, prefix="/api", tags=["jobs"])
app.include_router(clips.router, prefix="/api", tags=["clips"])
app.include_router(edit.router, prefix="/api", tags=["edit"])

# Serve generated clips and thumbnails
app.mount("/files", StaticFiles(directory=str(settings.storage_dir)), name="files")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
