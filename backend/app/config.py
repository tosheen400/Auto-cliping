from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Storage
    storage_dir: Path = Path("/app/storage")
    max_upload_mb: int = 2048

    # Redis / Celery
    redis_url: str = "redis://redis:6379/0"

    # AI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    transcription_provider: str = "local"  # "local" | "openai"
    whisper_model: str = "base"

    # Clip defaults
    clip_min_seconds: int = 20
    clip_max_seconds: int = 90
    clip_target_count: int = 5

    @property
    def uploads_dir(self) -> Path:
        return self.storage_dir / "uploads"

    @property
    def clips_dir(self) -> Path:
        return self.storage_dir / "clips"

    @property
    def jobs_dir(self) -> Path:
        return self.storage_dir / "jobs"

    def ensure_dirs(self) -> None:
        for p in (self.uploads_dir, self.clips_dir, self.jobs_dir):
            p.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.ensure_dirs()
    return s
