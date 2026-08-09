"""
Application configuration module.

Centralizes all configuration using Pydantic Settings.
All values are loaded from environment variables with local-development defaults.
"""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Main application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────
    app_name: str = "saar"
    app_env: str = "development"
    app_debug: bool = True
    app_version: str = "1.0.0"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    frontend_url: str = "http://localhost:3000"
    backend_url: str = "http://localhost:8000"

    # ── PostgreSQL ───────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "saar"
    postgres_user: str = "saar_admin"
    postgres_password: str = "local_saar_password"
    database_url: str = "postgresql+asyncpg://saar_admin:local_saar_password@localhost:5432/saar"

    # ── Redis ────────────────────────────────────
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_db: int = 1
    redis_rate_limit_db: int = 2

    # ── ChromaDB ─────────────────────────────────
    chroma_host: str = "localhost"
    chroma_port: int = 8000
    chroma_url: str = "http://localhost:8000"

    # ── JWT Authentication ───────────────────────
    jwt_algorithm: str = "RS256"
    jwt_private_key_path: str = "./keys/private.pem"
    jwt_public_key_path: str = "./keys/public.pem"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    # ── Ollama ───────────────────────────────────
    ollama_host: str = "localhost"
    ollama_port: int = 11434
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "llama3.2:1b"
    embedding_model: str = "nomic-embed-text"

    # ── AI Models ────────────────────────────────
    whisper_model: str = "./models/whisper-hinglish"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    whisper_language: str = "hi"
    whisper_task: str = "transcribe"
    whisper_prompt: str = ""
    diarization_model: str = "pyannote/speaker-diarization-3.1"
    huggingface_token: str = ""
    # ── Audio Processing ─────────────────────────
    audio_sample_rate: int = 16000
    audio_channels: int = 1
    audio_chunk_duration_sec: int = 1
    live_transcription_batch_sec: float = 6.0
    live_transcription_overlap_sec: float = 2.0

    # ── RAG Configuration ────────────────────────
    rag_chunk_size: int = 512
    rag_chunk_overlap: int = 50
    rag_top_k_retrieval: int = 20
    rag_top_k_rerank: int = 5

    # ── Rate Limiting ────────────────────────────
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    # ── ARQ Workers ──────────────────────────────
    arq_max_jobs: int = 10
    arq_job_timeout: int = 3600
    arq_queue_name: str = "arq:queue"

    # ── File Storage ─────────────────────────────
    upload_dir: str = "./data/uploads"
    audio_dir: str = "./data/audio"
    temp_dir: str = "./data/temp"
    max_upload_size_mb: int = 100

    # ── Logging ──────────────────────────────────
    log_level: str = "INFO"
    log_format: str = "json"

    # ── CORS ─────────────────────────────────────
    cors_origins: str = "http://localhost:3000,http://localhost:5173"
    cors_allow_credentials: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def max_upload_size_bytes(self) -> int:
        """Convert MB to bytes for upload size limit."""
        return self.max_upload_size_mb * 1024 * 1024

    def get_jwt_private_key(self) -> str:
        """Read the RSA private key from file."""
        key_path = Path(self.jwt_private_key_path)
        if key_path.exists():
            return key_path.read_text()
        return ""

    def get_jwt_public_key(self) -> str:
        """Read the RSA public key from file."""
        key_path = Path(self.jwt_public_key_path)
        if key_path.exists():
            return key_path.read_text()
        return ""


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()
