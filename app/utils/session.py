"""
Session management utilities for maintaining user state.
"""

import os
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from loguru import logger

from core.state import PantryState, StateManager


class SessionManager:
    """
    Manages user sessions and state persistence.
    """
    
    def __init__(self, session_timeout_hours: int = 24):
        self.state_manager = StateManager()
        self.session_timeout = timedelta(hours=session_timeout_hours)
        self.active_sessions: Dict[str, datetime] = {}
        logger.info("Session manager initialized")
    
    def create_session(self) -> str:
        """
        Create a new session.
        
        Returns:
            New session ID
        """
        session_id = str(uuid.uuid4())
        self.active_sessions[session_id] = datetime.now()
        
        # Create initial state
        initial_state = PantryState(session_id=session_id)
        self.state_manager.save_state(initial_state)
        
        logger.info(f"Created new session: {session_id}")
        return session_id
    
    def get_session_state(self, session_id: str) -> Optional[PantryState]:
        """
        Get state for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            PantryState object or None if session not found/expired
        """
        if not self.is_session_valid(session_id):
            return None
        
        # Update last access time
        self.active_sessions[session_id] = datetime.now()
        
        # Load state
        state = self.state_manager.load_state(session_id)
        if state is None:
            # Create new state if not found
            state = PantryState(session_id=session_id)
            self.state_manager.save_state(state)
        
        return state
    
    def update_session_state(self, state: PantryState) -> bool:
        """
        Update session state.
        
        Args:
            state: Updated PantryState object
            
        Returns:
            True if update successful
        """
        if not self.is_session_valid(state.session_id):
            return False
        
        # Update last access time
        self.active_sessions[state.session_id] = datetime.now()
        
        # Save state
        return self.state_manager.save_state(state)
    
    def is_session_valid(self, session_id: str) -> bool:
        """
        Check if session is valid and not expired.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if session is valid
        """
        if session_id not in self.active_sessions:
            # Check if session exists in storage
            existing_state = self.state_manager.load_state(session_id)
            if existing_state:
                self.active_sessions[session_id] = datetime.now()
                return True
            return False
        
        # Check if session has expired
        last_access = self.active_sessions[session_id]
        if datetime.now() - last_access > self.session_timeout:
            self.cleanup_session(session_id)
            return False
        
        return True
    
    def cleanup_session(self, session_id: str) -> bool:
        """
        Clean up expired session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if cleanup successful
        """
        try:
            # Remove from active sessions
            if session_id in self.active_sessions:
                del self.active_sessions[session_id]
            
            # Delete session data
            self.state_manager.delete_session(session_id)
            
            logger.info(f"Cleaned up session: {session_id}")
            return True
        
        except Exception as e:
            logger.error(f"Failed to cleanup session {session_id}: {e}")
            return False
    
    def cleanup_expired_sessions(self) -> int:
        """
        Clean up all expired sessions.
        
        Returns:
            Number of sessions cleaned up
        """
        expired_sessions = []
        current_time = datetime.now()
        
        for session_id, last_access in self.active_sessions.items():
            if current_time - last_access > self.session_timeout:
                expired_sessions.append(session_id)
        
        cleaned_count = 0
        for session_id in expired_sessions:
            if self.cleanup_session(session_id):
                cleaned_count += 1
        
        if cleaned_count > 0:
            logger.info(f"Cleaned up {cleaned_count} expired sessions")
        
        return cleaned_count
    
    def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Get session information.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session info dictionary or None
        """
        if not self.is_session_valid(session_id):
            return None
        
        state = self.state_manager.load_state(session_id)
        if not state:
            return None
        
        return {
            "session_id": session_id,
            "last_access": self.active_sessions.get(session_id, datetime.now()).isoformat(),
            "processing_stage": state.processing_stage,
            "has_images": len(state.uploaded_images) > 0,
            "has_ingredients": len(state.get_all_ingredients()) > 0,
            "has_recipes": state.recipe_generation is not None,
            "error_count": len(state.error_messages)
        }
    
    def list_active_sessions(self) -> List[Dict[str, Any]]:
        """
        List all active sessions with basic info.
        
        Returns:
            List of session info dictionaries
        """
        sessions = []
        
        for session_id in list(self.active_sessions.keys()):
            session_info = self.get_session_info(session_id)
            if session_info:
                sessions.append(session_info)
        
        return sessions


# Global session manager instance
session_manager = SessionManager(
    session_timeout_hours=int(os.getenv("SESSION_TIMEOUT", "24")) // 3600
)


__all__ = ['SessionManager', 'session_manager']
