"""User session management service."""
import asyncio
from typing import Dict, Optional
from models.schemas import UserSession, ConversationState, AppointmentData


class SessionManager:
    """Manages user sessions in memory."""

    def __init__(self):
        self.sessions: Dict[int, UserSession] = {}
        self.lock = asyncio.Lock()

    async def get_session(self, user_id: int) -> UserSession:
        """Get or create a user session."""
        async with self.lock:
            if user_id not in self.sessions:
                self.sessions[user_id] = UserSession(
                    user_id=user_id,
                    state=ConversationState.START,
                    data=AppointmentData()
                )
            return self.sessions[user_id]

    async def update_state(self, user_id: int, state: ConversationState):
        """Update user's conversation state."""
        session = await self.get_session(user_id)
        session.state = state

    async def update_data(self, user_id: int, **kwargs):
        """Update user's appointment data."""
        session = await self.get_session(user_id)
        for key, value in kwargs.items():
            if hasattr(session.data, key):
                setattr(session.data, key, value)

    async def set_event_id(self, user_id: int, event_id: str):
        """Set the current event ID for the user."""
        session = await self.get_session(user_id)
        session.current_event_id = event_id

    async def clear_session(self, user_id: int):
        """Clear a user's session."""
        async with self.lock:
            if user_id in self.sessions:
                del self.sessions[user_id]

    async def reset_state(self, user_id: int):
        """Reset user to start state but keep some data."""
        session = await self.get_session(user_id)
        session.state = ConversationState.START
        session.current_event_id = None


# Global session manager instance
session_manager = SessionManager()
