"""
ARQ worker settings and job registration.

Configures the ARQ worker with all background job functions,
queue definitions, Redis connection, and timeout settings.
"""

from arq.connections import RedisSettings
from src.core.config import get_settings
from src.workers.audio_worker import process_audio_chunk, process_full_recording
from src.workers.transcription_worker import index_transcript
from src.workers.rag_worker import ingest_knowledge_document
from src.workers.summary_worker import generate_summary
from src.workers.action_items_worker import extract_action_items
from src.workers.cleanup_worker import cleanup_temp_files

settings = get_settings()


class WorkerSettings:
    """ARQ worker configuration."""

    functions = [
        process_audio_chunk,
        process_full_recording,
        index_transcript,
        ingest_knowledge_document,
        generate_summary,
        extract_action_items,
        cleanup_temp_files,
    ]

    redis_settings = RedisSettings(
        host=settings.redis_host,
        port=settings.redis_port,
    )

    max_jobs = settings.arq_max_jobs
    job_timeout = settings.arq_job_timeout
    max_tries = 3
    health_check_interval = 30
    queue_name = settings.arq_queue_name
