"""
Session management endpoints.

GET /api/v1/projects/{project_id}/sessions    — List sessions per project
GET /api/v1/sessions/{session_id}             — Get session details with transcript
"""

import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, status, Depends

from src.core import (
    SessionResponse, SessionInfo, ErrorResponse
)
from src.api.dependencies import (
    get_db, validate_project_id, validate_session_id,
    get_correlation_id, get_pagination_params
)
from src.services import SessionCoordinator, ProjectRegistry, EventStore

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# List Sessions per Project
# ============================================================================

@router.get(
    "/projects/{project_id}/sessions",
    response_model=list[SessionResponse],
)
async def list_project_sessions(
    project_id: str = Depends(validate_project_id),
    db = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
    pagination: tuple = Depends(get_pagination_params),
) -> list[SessionResponse]:
    """
    List all sessions for a project.

    Delegates to SessionCoordinator and ProjectRegistry services.

    Args:
        project_id: Project ID to filter sessions
        db: Database session
        pagination: Skip and limit parameters
        correlation_id: Request trace ID

    Returns:
        List of sessions with basic info (transcript not included for brevity in lists)

    Raises:
        404: If project not found
    """
    skip, limit = pagination

    logger.info(
        f"[{correlation_id}] Listing sessions for project {project_id} "
        f"(skip={skip}, limit={limit})"
    )

    try:
        # Create services
        event_store = EventStore(db)
        project_registry = ProjectRegistry(db, event_store)
        session_coordinator = SessionCoordinator(db, event_store, project_registry)

        # Verify project exists
        uuid_str = project_id.split("_")[1]
        project = await project_registry.get_project(UUID(uuid_str), correlation_id)
        
        if not project:
            logger.warning(f"[{correlation_id}] Project not found: {project_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project not found: {project_id}",
            )
        
        # List sessions
        sessions = await session_coordinator.list_sessions(
            project_id=project.id,
            skip=skip,
            limit=limit,
            correlation_id=correlation_id,
        )
        
        return [
            SessionResponse(
                session_id=f"SES_{str(s.id)}",
                project_id=project_id,
                created_at=s.created_at.isoformat(),
                updated_at=s.updated_at.isoformat(),
                message_count=len(s.transcript) if s.transcript else 0,
                transcript=[],  # Don't include full transcript in list
            )
            for s in sessions
        ]
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{correlation_id}] Error listing sessions: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list sessions",
        )


# ============================================================================
# Get Session with Transcript
# ============================================================================

@router.get(
    "/sessions/{session_id}",
    response_model=SessionResponse,
    responses={404: {"model": ErrorResponse, "description": "Session not found"}},
)
async def get_session(
    session_id: str = Depends(validate_session_id),
    db = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
) -> SessionResponse:
    """
    Get session details with full transcript.

    Delegates to SessionCoordinator service.

    Args:
        session_id: Session ID to retrieve
        db: Database session
        correlation_id: Request trace ID

    Returns:
        Session metadata including full transcript

    Raises:
        404: If session not found
    """
    logger.info(f"[{correlation_id}] Getting session: {session_id}")

    try:
        # Create services
        event_store = EventStore(db)
        project_registry = ProjectRegistry(db, event_store)
        session_coordinator = SessionCoordinator(db, event_store, project_registry)

        # Extract UUID from prefixed ID
        uuid_str = session_id.split("_")[1]

        session = await session_coordinator.get_session(UUID(uuid_str), correlation_id)
        
        if not session:
            logger.warning(f"[{correlation_id}] Session not found: {session_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session not found: {session_id}",
            )
        
        # Get project for response
        project_id = f"PRJ_{str(session.project_id)}"
        
        return SessionResponse(
            session_id=session_id,
            project_id=project_id,
            created_at=session.created_at.isoformat(),
            updated_at=session.updated_at.isoformat(),
            message_count=len(session.transcript) if session.transcript else 0,
            transcript=session.transcript or [],
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{correlation_id}] Error getting session: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get session",
        )
