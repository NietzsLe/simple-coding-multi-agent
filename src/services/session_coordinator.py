"""
Session Coordinator service.

Manages chat session state, transcript handling, and lifecycle.
Coordinates with EventStore and ProjectRegistry.
"""

import logging
from datetime import datetime
from uuid import UUID
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import and_

from src.core import generate_session_id
from src.db.models import Session as SessionModel, Project
from src.services.event_store import EventStore
from src.services.project_registry import ProjectRegistry

logger = logging.getLogger(__name__)


class SessionCoordinator:
    """
    Manages chat sessions for projects.
    
    Responsibilities:
    - Create sessions per project
    - Append messages to transcript (JSONB)
    - Query session state
    - Manage session lifecycle
    """
    
    def __init__(
        self,
        db: Session,
        event_store: EventStore,
        project_registry: ProjectRegistry,
    ):
        """
        Initialize SessionCoordinator.
        
        Args:
            db: SQLAlchemy session
            event_store: EventStore for auditing
            project_registry: ProjectRegistry for validation
        """
        self.db = db
        self.event_store = event_store
        self.project_registry = project_registry
    
    
    async def create_session(
        self,
        project_id: UUID,
        correlation_id: str,
    ) -> SessionModel:
        """
        Create a new chat session for a project.
        
        Sessions are implicit (created on first chat message).
        This method can be called explicitly or by chat endpoint.
        
        Args:
            project_id: Project to create session for
            correlation_id: Request trace ID
        
        Returns:
            Created Session record
        
        Raises:
            ValueError: If project not found
            Exception: Database errors
        """
        logger.info(
            f"[{correlation_id}] Creating session for project {project_id}"
        )
        
        try:
            # Verify project exists
            project = await self.project_registry.get_project(project_id, correlation_id)
            if not project:
                raise ValueError(f"Project not found: {project_id}")
            
            # Generate session ID
            session_id = generate_session_id()
            session_uuid = UUID(session_id.split("_")[1])
            
            # Create session
            session = SessionModel(
                id=session_uuid,
                project_id=project_id,
                transcript=[],  # Empty transcript
                created_at=datetime.utcnow(),
            )
            
            self.db.add(session)
            self.db.flush()
            
            # Record event
            await self.event_store.record_event(
                job_id=None,
                event_type="SessionCreated",
                payload={
                    "session_id": session_id,
                    "project_id": str(project_id),
                },
                correlation_id=correlation_id,
            )
            
            logger.info(f"[{correlation_id}] Session created: {session_id}")
            return session
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"[{correlation_id}] Error creating session: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    
    async def get_session(
        self,
        session_id: UUID,
        correlation_id: str,
    ) -> SessionModel | None:
        """
        Get session by ID.
        
        Args:
            session_id: Session UUID
            correlation_id: Request trace ID
        
        Returns:
            Session record or None if not found
        """
        try:
            session = self.db.query(SessionModel).filter(
                SessionModel.id == session_id
            ).first()
            
            if session:
                logger.debug(f"[{correlation_id}] Found session: {session_id}")
            else:
                logger.debug(f"[{correlation_id}] Session not found: {session_id}")
            
            return session
        
        except Exception as e:
            logger.error(f"[{correlation_id}] Error getting session: {e}", exc_info=True)
            raise
    
    
    async def list_sessions(
        self,
        project_id: UUID,
        skip: int = 0,
        limit: int = 100,
        correlation_id: str = "",
    ) -> list[SessionModel]:
        """
        List all sessions for a project.
        
        Args:
            project_id: Project to query sessions for
            skip: Pagination offset
            limit: Pagination limit
            correlation_id: Request trace ID
        
        Returns:
            List of sessions, ordered by creation DESC
        
        Raises:
            ValueError: If project not found
            Exception: Database errors
        """
        logger.debug(
            f"[{correlation_id}] Listing sessions for project {project_id} "
            f"(skip={skip}, limit={limit})"
        )
        
        try:
            # Verify project exists
            project = await self.project_registry.get_project(project_id, correlation_id)
            if not project:
                raise ValueError(f"Project not found: {project_id}")
            
            sessions = self.db.query(SessionModel).filter(
                SessionModel.project_id == project_id
            ).order_by(
                SessionModel.created_at.desc()
            ).offset(skip).limit(limit).all()
            
            logger.debug(f"[{correlation_id}] Listed {len(sessions)} sessions")
            return sessions
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"[{correlation_id}] Error listing sessions: {e}", exc_info=True)
            raise
    
    
    async def append_message(
        self,
        session_id: UUID,
        role: str,
        content: str,
        context: dict | None = None,
        correlation_id: str = "",
    ) -> SessionModel:
        """
        Append a message to session transcript.
        
        Appends to JSONB array. Each message includes:
        - role: "user" or "assistant"
        - content: message text
        - timestamp: ISO 8601
        - context: optional metadata
        
        Args:
            session_id: Session to append to
            role: Message role (user or assistant)
            content: Message text
            context: Optional context/metadata
            correlation_id: Request trace ID
        
        Returns:
            Updated Session record
        
        Raises:
            ValueError: If session not found
            Exception: Database errors
        """
        logger.debug(
            f"[{correlation_id}] Appending message to session {session_id}: "
            f"role={role}, len={len(content)}"
        )
        
        try:
            session = await self.get_session(session_id, correlation_id)
            if not session:
                raise ValueError(f"Session not found: {session_id}")
            
            # Initialize transcript if None
            if session.transcript is None:
                session.transcript = []
            
            # Append message
            message = {
                "role": role,
                "content": content,
                "timestamp": datetime.utcnow().isoformat(),
            }
            
            if context:
                message["context"] = context
            
            session.transcript.append(message)
            session.updated_at = datetime.utcnow()
            
            self.db.flush()
            
            logger.debug(
                f"[{correlation_id}] Message appended: session {session_id} "
                f"now has {len(session.transcript)} messages"
            )
            
            return session
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"[{correlation_id}] Error appending message: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    
    async def get_transcript(
        self,
        session_id: UUID,
        correlation_id: str,
    ) -> list[dict]:
        """
        Get full transcript for a session.
        
        Args:
            session_id: Session to query
            correlation_id: Request trace ID
        
        Returns:
            List of messages (empty if session not found)
        """
        try:
            session = await self.get_session(session_id, correlation_id)
            if not session:
                logger.warning(f"[{correlation_id}] Session not found: {session_id}")
                return []
            
            transcript = session.transcript or []
            logger.debug(
                f"[{correlation_id}] Retrieved transcript: "
                f"{len(transcript)} messages"
            )
            return transcript
        
        except Exception as e:
            logger.error(f"[{correlation_id}] Error getting transcript: {e}", exc_info=True)
            raise


def get_session_coordinator(
    db: Session,
    event_store: EventStore,
    project_registry: ProjectRegistry,
) -> SessionCoordinator:
    """
    Dependency injection factory for SessionCoordinator.
    
    Args:
        db: Database session
        event_store: EventStore instance
        project_registry: ProjectRegistry instance
    
    Returns:
        SessionCoordinator instance
    """
    return SessionCoordinator(db, event_store, project_registry)
