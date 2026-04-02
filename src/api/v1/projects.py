"""
Project management endpoints.

POST   /api/v1/projects/register    — Register new project
GET    /api/v1/projects             — List all projects
GET    /api/v1/projects/{id}        — Get project details
DELETE /api/v1/projects/{id}        — Delete project
"""

import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, status, Depends

from src.core import (
    ProjectMetadata, ProjectResponse, RegisterProjectRequest,
    ErrorResponse
)
from src.api.dependencies import (
    get_db, validate_project_id, get_correlation_id, get_pagination_params
)
from src.services import ProjectRegistry, EventStore

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# Register Project
# ============================================================================

@router.post(
    "/projects/register",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse, "description": "Project already exists"}},
)
async def register_project(
    request: RegisterProjectRequest,
    db = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
) -> ProjectResponse:
    """
    Register a new local project.

    Delegates to ProjectRegistry service for validation and creation.

    Args:
        request: Project registration request with metadata
        db: Database session
        correlation_id: Request trace ID

    Returns:
        Created project metadata

    Raises:
        409: If project path already registered
        400: If path doesn't exist or is invalid
    """
    logger.info(
        f"[{correlation_id}] Registering project: {request.project_name} "
        f"at {request.local_root_path}"
    )

    try:
        # Create services
        event_store = EventStore(db)
        project_registry = ProjectRegistry(db, event_store)

        # Delegate to ProjectRegistry service
        project = await project_registry.register_project(
            project_name=request.project_name,
            local_root_path=request.local_root_path,
            git_remote_optional=request.git_remote_optional,
            default_branch=request.default_branch,
            workspace_profile=request.workspace_profile,
            sync_policy=request.sync_policy,
            quality_check_profile=request.quality_check_profile,
            correlation_id=correlation_id,
        )
        
        db.commit()  # Commit service changes
        
        logger.info(f"[{correlation_id}] Project registered: {project.id}")
        
        return ProjectResponse(
            project_id=f"PRJ_{str(project.id)}",
            project_name=project.name,
            local_root_path=project.local_root_path,
            git_remote_optional=project.git_remote_optional,
            default_branch=project.default_branch,
            workspace_profile=project.workspace_profile,
            sync_policy=project.sync_policy,
            quality_check_profile=project.quality_check_profile,
            created_at=project.created_at.isoformat(),
            updated_at=project.updated_at.isoformat(),
            is_active=True,
        )
    
    except ValueError as e:
        logger.warning(f"[{correlation_id}] Validation error: {e}")
        db.rollback()
        
        # Determine status code based on error message
        if "already registered" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=str(e),
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{correlation_id}] Error registering project: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to register project",
        )


# ============================================================================
# List Projects
# ============================================================================

@router.get(
    "/projects",
    response_model=list[ProjectResponse],
)
async def list_projects(
    db = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
    pagination: tuple = Depends(get_pagination_params),
) -> list[ProjectResponse]:
    """
    List all registered projects.

    Delegates to ProjectRegistry service.

    Args:
        db: Database session
        pagination: Skip and limit parameters
        correlation_id: Request trace ID

    Returns:
        List of active projects
    """
    skip, limit = pagination

    logger.info(f"[{correlation_id}] Listing projects (skip={skip}, limit={limit})")

    try:
        # Create services
        event_store = EventStore(db)
        project_registry = ProjectRegistry(db, event_store)

        projects = await project_registry.list_projects(skip=skip, limit=limit, correlation_id=correlation_id)
        
        return [
            ProjectResponse(
                project_id=f"PRJ_{str(p.id)}",
                project_name=p.name,
                local_root_path=p.local_root_path,
                git_remote_optional=p.git_remote_optional,
                default_branch=p.default_branch,
                workspace_profile=p.workspace_profile,
                sync_policy=p.sync_policy,
                quality_check_profile=p.quality_check_profile,
                created_at=p.created_at.isoformat(),
                updated_at=p.updated_at.isoformat(),
                is_active=True,
            )
            for p in projects
        ]
    
    except Exception as e:
        logger.error(f"[{correlation_id}] Error listing projects: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list projects",
        )


# ============================================================================
# Get Project
# ============================================================================

@router.get(
    "/projects/{project_id}",
    response_model=ProjectResponse,
    responses={404: {"model": ErrorResponse, "description": "Project not found"}},
)
async def get_project(
    project_id: str = Depends(validate_project_id),
    db = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
) -> ProjectResponse:
    """
    Get details for a specific project.

    Delegates to ProjectRegistry service.

    Args:
        project_id: Project ID to retrieve
        db: Database session
        correlation_id: Request trace ID

    Returns:
        Project metadata

    Raises:
        404: If project not found
    """
    logger.info(f"[{correlation_id}] Getting project: {project_id}")

    try:
        # Create services
        event_store = EventStore(db)
        project_registry = ProjectRegistry(db, event_store)

        # Extract UUID from prefixed ID
        uuid_str = project_id.split("_")[1]

        project = await project_registry.get_project(UUID(uuid_str), correlation_id)
        
        if not project:
            logger.warning(f"[{correlation_id}] Project not found: {project_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project not found: {project_id}",
            )
        
        return ProjectResponse(
            project_id=project_id,
            project_name=project.name,
            local_root_path=project.local_root_path,
            git_remote_optional=project.git_remote_optional,
            default_branch=project.default_branch,
            workspace_profile=project.workspace_profile,
            sync_policy=project.sync_policy,
            quality_check_profile=project.quality_check_profile,
            created_at=project.created_at.isoformat(),
            updated_at=project.updated_at.isoformat(),
            is_active=True,
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{correlation_id}] Error getting project: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get project",
        )


# ============================================================================
# Delete Project (Soft Delete)
# ============================================================================

@router.delete(
    "/projects/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"model": ErrorResponse, "description": "Project not found"}},
)
async def delete_project(
    project_id: str = Depends(validate_project_id),
    db = Depends(get_db),
    correlation_id: str = Depends(get_correlation_id),
) -> None:
    """
    Soft-delete a project.

    Delegates to ProjectRegistry service.
    Project data is retained for audit trail; queries filter by deleted_at.

    Args:
        project_id: Project ID to delete
        db: Database session
        correlation_id: Request trace ID

    Raises:
        404: If project not found
    """
    logger.info(f"[{correlation_id}] Deleting project: {project_id}")

    try:
        # Create services
        event_store = EventStore(db)
        project_registry = ProjectRegistry(db, event_store)

        # Extract UUID from prefixed ID
        uuid_str = project_id.split("_")[1]

        deleted = await project_registry.delete_project(UUID(uuid_str), correlation_id)
        
        if not deleted:
            logger.warning(f"[{correlation_id}] Project not found: {project_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project not found: {project_id}",
            )
        
        db.commit()  # Commit service changes
        
        logger.info(f"[{correlation_id}] Project deleted: {project_id}")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{correlation_id}] Error deleting project: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete project",
        )
