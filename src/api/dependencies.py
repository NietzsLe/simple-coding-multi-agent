"""
API dependencies for FastAPI endpoints.

Database sessions, validation, and request context.
"""

import logging
from typing import Annotated, Optional
from pathlib import Path

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.db import get_db_session
from src.core.utils import validate_id_prefix, ID_PREFIX_PROJECT, ID_PREFIX_SESSION, ID_PREFIX_JOB

logger = logging.getLogger(__name__)


# ============================================================================
# Database Session Dependency
# ============================================================================

def get_db() -> Session:
    """
    Get a database session for use in endpoints.
    
    Usage:
        @app.get("/items")
        async def list_items(db: Annotated[Session, Depends(get_db)]):
            return db.query(Item).all()
    """
    session = get_db_session()
    try:
        yield session
    except Exception as e:
        logger.error(f"Database error: {e}")
        session.rollback()
        raise
    finally:
        session.close()


# Type alias for convenience
DbSession = Annotated[Session, Depends(get_db)]


# ============================================================================
# Project ID Validation
# ============================================================================

def validate_project_id(project_id: str) -> str:
    """
    Validate that a project_id has correct format.
    
    Args:
        project_id: Project ID string (should start with PRJ_)
    
    Raises:
        HTTPException: If format is invalid
    
    Returns:
        Valid project_id
    """
    if not validate_id_prefix(project_id, ID_PREFIX_PROJECT):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid project_id format. Must start with {ID_PREFIX_PROJECT}",
        )
    return project_id


ProjectId = Annotated[str, Depends(validate_project_id)]


# ============================================================================
# Session ID Validation
# ============================================================================

def validate_session_id(session_id: str) -> str:
    """
    Validate that a session_id has correct format.
    
    Args:
        session_id: Session ID string (should start with SES_)
    
    Raises:
        HTTPException: If format is invalid
    
    Returns:
        Valid session_id
    """
    if not validate_id_prefix(session_id, ID_PREFIX_SESSION):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid session_id format. Must start with {ID_PREFIX_SESSION}",
        )
    return session_id


SessionId = Annotated[str, Depends(validate_session_id)]


# ============================================================================
# Job ID Validation
# ============================================================================

def validate_job_id(job_id: str) -> str:
    """
    Validate that a job_id has correct format.
    
    Args:
        job_id: Job ID string (should start with JOB_)
    
    Raises:
        HTTPException: If format is invalid
    
    Returns:
        Valid job_id
    """
    if not validate_id_prefix(job_id, ID_PREFIX_JOB):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid job_id format. Must start with {ID_PREFIX_JOB}",
        )
    return job_id


JobId = Annotated[str, Depends(validate_job_id)]


# ============================================================================
# Path Validation
# ============================================================================

def validate_local_path(local_root_path: str) -> Path:
    """
    Validate that a local path exists and is accessible.
    
    Args:
        local_root_path: Absolute filesystem path
    
    Raises:
        HTTPException: If path invalid or inaccessible
    
    Returns:
        Absolute Path object
    """
    try:
        path = Path(local_root_path).resolve()
        
        # Check exists
        if not path.exists():
            raise HTTPException(
                status_code=400,
                detail=f"Path does not exist: {local_root_path}",
            )
        
        # Check is directory
        if not path.is_dir():
            raise HTTPException(
                status_code=400,
                detail=f"Path is not a directory: {local_root_path}",
            )
        
        # Check readable
        if not path.stat().st_mode & 0o400:
            raise HTTPException(
                status_code=400,
                detail=f"Path is not readable: {local_root_path}",
            )
        
        return path
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Path validation error for {local_root_path}: {e}")
        raise HTTPException(
            status_code=400,
            detail=f"Invalid path: {str(e)}",
        )


LocalPath = Annotated[Path, Depends(validate_local_path)]


# ============================================================================
# Request Context
# ============================================================================

def get_correlation_id(request: Request) -> str:
    """
    Get correlation ID from request context.
    
    Falls back to generating one if not in headers.
    """
    return getattr(request.state, "correlation_id", "unknown")


CorrelationId = Annotated[str, Depends(get_correlation_id)]


# ============================================================================
# Optional Request Parameters
# ============================================================================

def get_pagination_params(
    skip: int = 0,
    limit: int = 20,
) -> tuple[int, int]:
    """
    Validate pagination parameters.
    
    Args:
        skip: Number of items to skip (default: 0)
        limit: Number of items to return (default: 20, max: 100)
    
    Returns:
        Tuple of (skip, limit)
    """
    # Validate limits
    if skip < 0:
        raise HTTPException(status_code=400, detail="skip must be >= 0")
    
    if limit < 1:
        raise HTTPException(status_code=400, detail="limit must be >= 1")
    
    if limit > 100:
        limit = 100  # Cap at 100
    
    return skip, limit


PaginationParams = Annotated[tuple[int, int], Depends(get_pagination_params)]


# ============================================================================
# Service Layer Dependencies
# ============================================================================

def get_event_store(db: DbSession):
    """Get EventStore service instance."""
    from src.services import EventStore
    return EventStore(db)


def get_project_registry(
    db: DbSession,
    event_store=Depends(get_event_store),
):
    """Get ProjectRegistry service instance."""
    from src.services import ProjectRegistry
    return ProjectRegistry(db, event_store)


def get_session_coordinator(
    db: DbSession,
    event_store=Depends(get_event_store),
    project_registry=Depends(get_project_registry),
):
    """Get SessionCoordinator service instance."""
    from src.services import SessionCoordinator
    return SessionCoordinator(db, event_store, project_registry)


def get_job_coordinator(
    db: DbSession,
    event_store=Depends(get_event_store),
):
    """Get JobCoordinator service instance."""
    from src.services import JobCoordinator
    return JobCoordinator(db, event_store)
