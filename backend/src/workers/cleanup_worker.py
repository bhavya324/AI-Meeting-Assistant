"""
Cleanup worker.

Periodic background job for removing temporary files and
old completed processing jobs.
"""

import os
import time
import structlog
from src.core.config import get_settings

settings = get_settings()
logger = structlog.get_logger(__name__)


async def cleanup_temp_files(ctx):
    """Remove temporary files older than 24 hours."""
    temp_dir = settings.temp_dir
    if not os.path.exists(temp_dir):
        return {"cleaned": 0}

    cutoff = time.time() - 86400  # 24 hours
    cleaned = 0

    for root, dirs, files in os.walk(temp_dir):
        for f in files:
            file_path = os.path.join(root, f)
            try:
                if os.path.getmtime(file_path) < cutoff:
                    os.remove(file_path)
                    cleaned += 1
            except OSError:
                pass

    await logger.ainfo("Cleanup completed", files_removed=cleaned)
    return {"cleaned": cleaned}
