"""
Generic async CRUD repository base class.

Provides reusable create, read, update, delete, and list operations
for any SQLAlchemy model. All repositories extend this base.
"""

from typing import Any, Generic, List, Optional, Type, TypeVar
from uuid import UUID

from sqlalchemy import Select, func, select, delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    """Generic async CRUD repository for SQLAlchemy models."""

    def __init__(self, model: Type[ModelT], session: AsyncSession) -> None:
        self.model = model
        self.session = session

    async def create(self, **kwargs: Any) -> ModelT:
        """Create and persist a new entity."""
        instance = self.model(**kwargs)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def get_by_id(self, entity_id: UUID) -> Optional[ModelT]:
        """Retrieve an entity by its UUID primary key."""
        stmt = select(self.model).where(self.model.id == entity_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_field(self, field_name: str, value: Any) -> Optional[ModelT]:
        """Retrieve a single entity by any field value."""
        column = getattr(self.model, field_name)
        stmt = select(self.model).where(column == value)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_all(
        self,
        filters: Optional[dict[str, Any]] = None,
        offset: int = 0,
        limit: int = 20,
        order_by: str = "created_at",
        order_desc: bool = True,
    ) -> tuple[List[ModelT], int]:
        """
        List entities with optional filtering, pagination, and sorting.

        Returns a tuple of (items, total_count).
        """
        stmt = select(self.model)
        count_stmt = select(func.count()).select_from(self.model)

        if filters:
            for field_name, value in filters.items():
                if hasattr(self.model, field_name) and value is not None:
                    column = getattr(self.model, field_name)
                    stmt = stmt.where(column == value)
                    count_stmt = count_stmt.where(column == value)

        # Get total count
        count_result = await self.session.execute(count_stmt)
        total = count_result.scalar() or 0

        # Apply ordering
        if hasattr(self.model, order_by):
            order_column = getattr(self.model, order_by)
            stmt = stmt.order_by(order_column.desc() if order_desc else order_column.asc())

        stmt = stmt.offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        items = list(result.scalars().all())

        return items, total

    async def update_by_id(self, entity_id: UUID, **kwargs: Any) -> Optional[ModelT]:
        """Update an entity by ID with the provided fields."""
        # Remove None values to avoid overwriting with nulls
        update_data = {k: v for k, v in kwargs.items() if v is not None}
        if not update_data:
            return await self.get_by_id(entity_id)

        stmt = (
            update(self.model)
            .where(self.model.id == entity_id)
            .values(**update_data)
            .returning(self.model)
        )
        result = await self.session.execute(stmt)
        await self.session.flush()
        instance = result.scalar_one_or_none()
        if instance:
            await self.session.refresh(instance)
        return instance

    async def delete_by_id(self, entity_id: UUID) -> bool:
        """Delete an entity by ID. Returns True if deleted."""
        stmt = delete(self.model).where(self.model.id == entity_id)
        result = await self.session.execute(stmt)
        await self.session.flush()
        return result.rowcount > 0

    async def exists(self, entity_id: UUID) -> bool:
        """Check if an entity exists by ID."""
        stmt = select(func.count()).select_from(self.model).where(self.model.id == entity_id)
        result = await self.session.execute(stmt)
        return (result.scalar() or 0) > 0

    async def bulk_create(self, items: List[dict[str, Any]]) -> List[ModelT]:
        """Create multiple entities in a single flush."""
        instances = [self.model(**item) for item in items]
        self.session.add_all(instances)
        await self.session.flush()
        for instance in instances:
            await self.session.refresh(instance)
        return instances
