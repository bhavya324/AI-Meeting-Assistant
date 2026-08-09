"""
Abstract integration interface.

Defines the contract for all external service integrations.
Implementations will be added for Jira, Asana, and Slack in future versions.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from uuid import UUID


class IntegrationBase(ABC):
    """Abstract base class for external service integrations."""

    @property
    @abstractmethod
    def integration_type(self) -> str:
        """Unique identifier for this integration type."""
        ...

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Human-readable name for the integration."""
        ...

    @abstractmethod
    async def authenticate(self, config: Dict[str, Any]) -> bool:
        """Validate integration credentials."""
        ...

    @abstractmethod
    async def create_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a task in the external service."""
        ...

    @abstractmethod
    async def sync_status(self, external_id: str) -> Dict[str, Any]:
        """Sync task status from external service."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the external service is reachable."""
        ...
