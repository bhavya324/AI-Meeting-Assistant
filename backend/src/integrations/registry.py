"""
Integration registry.

Central registry for discovering and instantiating integration implementations.
Extensible for adding Jira, Asana, Slack integrations in future versions.
"""

from typing import Dict, Optional, Type
from src.integrations.base import IntegrationBase


class IntegrationRegistry:
    """Registry for managing available integrations."""

    def __init__(self):
        self._integrations: Dict[str, Type[IntegrationBase]] = {}

    def register(self, integration_class: Type[IntegrationBase]) -> None:
        """Register a new integration implementation."""
        instance = integration_class.__new__(integration_class)
        self._integrations[instance.integration_type] = integration_class

    def get(self, integration_type: str) -> Optional[Type[IntegrationBase]]:
        """Get an integration class by type."""
        return self._integrations.get(integration_type)

    def list_available(self) -> list[str]:
        """List all registered integration types."""
        return list(self._integrations.keys())


# Global registry singleton
registry = IntegrationRegistry()
