"""
Processing job repository.

Data access layer for background job tracking and status management.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.processing_job import ProcessingJob
from src.repositories.base import BaseRepository


class ProcessingJobRepository(BaseRepository[ProcessingJob]):
    """Repository for processing job data access operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ProcessingJob, session)

    async def list_by_meeting(self, meeting_id: UUID) -> List[ProcessingJob]:
        """List all processing jobs for a meeting."""
        stmt = (
            select(ProcessingJob)
            .where(ProcessingJob.meeting_id == meeting_id)
            .order_by(ProcessingJob.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_active_by_meeting(self, meeting_id: UUID, job_type: str) -> Optional[ProcessingJob]:
        """Get the active (queued/running) job of a given type for a meeting."""
        stmt = (
            select(ProcessingJob)
            .where(ProcessingJob.meeting_id == meeting_id)
            .where(ProcessingJob.job_type == job_type)
            .where(ProcessingJob.status.in_(["queued", "running"]))
            .order_by(ProcessingJob.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_progress(self, job_id: UUID, progress: float,
                               status: str = None) -> Optional[ProcessingJob]:
        """Update job progress and optionally status."""
        kwargs = {"progress": progress}
        if status:
            kwargs["status"] = status
        return await self.update_by_id(job_id, **kwargs)
