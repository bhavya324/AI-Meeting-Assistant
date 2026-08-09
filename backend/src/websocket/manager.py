"""
WebSocket connection manager.

Manages active WebSocket connections, room membership (per meeting),
and message broadcasting for real-time transcript updates.
"""

import json
from typing import Dict, List, Set
from fastapi import WebSocket
import structlog

logger = structlog.get_logger(__name__)


class ConnectionManager:
    """Manages WebSocket connections and room-based broadcasting."""

    def __init__(self):
        self._active_connections: Dict[str, List[WebSocket]] = {}
        self._user_connections: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, meeting_id: str, user_id: str):
        """Accept a WebSocket connection and add to a meeting room."""
        await websocket.accept()
        if meeting_id not in self._active_connections:
            self._active_connections[meeting_id] = []
        self._active_connections[meeting_id].append(websocket)
        self._user_connections[user_id] = websocket
        await logger.ainfo("WebSocket connected", meeting_id=meeting_id, user_id=user_id)

    async def disconnect(self, websocket: WebSocket, meeting_id: str, user_id: str):
        """Remove a WebSocket connection from a meeting room."""
        if meeting_id in self._active_connections:
            if websocket in self._active_connections[meeting_id]:
                self._active_connections[meeting_id].remove(websocket)
            if not self._active_connections[meeting_id]:
                del self._active_connections[meeting_id]
        self._user_connections.pop(user_id, None)
        await logger.ainfo("WebSocket disconnected", meeting_id=meeting_id, user_id=user_id)

    async def broadcast_to_meeting(self, meeting_id: str, message: dict):
        """Send a message to all connections in a meeting room."""
        connections = self._active_connections.get(meeting_id, [])
        dead_connections = []
        for connection in connections:
            try:
                await connection.send_json(message)
            except Exception:
                dead_connections.append(connection)

        for dead in dead_connections:
            if dead in self._active_connections.get(meeting_id, []):
                self._active_connections[meeting_id].remove(dead)

    async def send_to_user(self, user_id: str, message: dict):
        """Send a message to a specific user's WebSocket connection."""
        connection = self._user_connections.get(user_id)
        if connection:
            try:
                await connection.send_json(message)
            except Exception:
                self._user_connections.pop(user_id, None)

    def get_meeting_connection_count(self, meeting_id: str) -> int:
        """Get the number of active connections in a meeting room."""
        return len(self._active_connections.get(meeting_id, []))

    def get_active_meetings(self) -> List[str]:
        """Get list of meeting IDs with active WebSocket connections."""
        return list(self._active_connections.keys())


# Global singleton
manager = ConnectionManager()
