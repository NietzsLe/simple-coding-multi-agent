"""
Project Registry service.

Handles project lifecycle, validation, and querying.
Coordinates with EventStore for audit trail.
"""

import logging
from datetime import datetime
from uuid import UUID
from pathlib import Path

from sqlalchemy.orm import Session
from sqlalchemy import and_

from src.core import ProjectMetadata, generate_project_id
from src.db.models import Project
from src.services.event_store import EventStore

logger = logging.getLogger(__name__)


class ProjectRegistry:
    """
    Registry and lifecycle manager for projects.
    
    Responsibilities:
    - Validate project paths
    - Register new projects
    - Query project details
    - Soft delete (archive) projects
    - Ensure uniqueness (one project per path)
    """
    
    def __init__(self, db: Session, event_store: EventStore):
        """
        Initialize ProjectRegistry.
        
        Args:
            db: SQLAlchemy session
            event_store: EventStore for auditing
        """
        self.db = db
        self.event_store = event_store
    
    
    async def validate_path(
        self,
        local_root_path: str,
        correlation_id: str,
    ) -> bool:
        """
        Validate that path exists and is accessible.
        
        Args:
            local_root_path: Path to validate
            correlation_id: Request trace ID
        
        Returns:
            True if valid, False otherwise
        
        Raises:
            ValueError: If path is invalid
        """
        logger.debug(f"[{correlation_id}] Validating path: {local_root_path}")
        
        try:
            path = Path(local_root_path)
            
            if not path.exists():
                logger.warning(f"[{correlation_id}] Path does not exist: {local_root_path}")
                raise ValueError(f"Path does not exist: {local_root_path}")
            
            if not path.is_dir():
                logger.warning(f"[{correlation_id}] Path is not a directory: {local_root_path}")
                raise ValueError(f"Path is not a directory: {local_root_path}")
            
            # Check readability by attempting to list directory
            try:
                list(path.iterdir())
            except PermissionError:
                logger.warning(f"[{correlation_id}] Path is not readable: {local_root_path}")
                raise ValueError(f"Path is not readable: {local_root_path}")
            
            logger.debug(f"[{correlation_id}] Path validation passed: {local_root_path}")
            return True
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"[{correlation_id}] Error validating path: {e}", exc_info=True)
            raise ValueError(f"Failed to validate path: {str(e)}") from e
    
    
    async def check_path_unique(
        self,
        local_root_path: str,
        correlation_id: str,
        exclude_project_id: UUID | None = None,
    ) -> bool:
        """
        Check if path is unique (not already registered).
        
        Args:
            local_root_path: Path to check
            correlation_id: Request trace ID
            exclude_project_id: Optional project to ignore (for updates)
        
        Returns:
            True if unique, False if already registered
        """
        logger.debug(f"[{correlation_id}] Checking path uniqueness: {local_root_path}")
        
        try:
            query = self.db.query(Project).filter(
                and_(
                    Project.local_root_path == local_root_path,
                    Project.deleted_at.is_(None),
                )
            )
            
            if exclude_project_id:
                query = query.filter(Project.id != exclude_project_id)
            
            existing = query.first()
            
            if existing:
                logger.warning(
                    f"[{correlation_id}] Path already registered: {local_root_path}"
                )
                return False
            
            logger.debug(f"[{correlation_id}] Path is unique: {local_root_path}")
            return True
        
        except Exception as e:
            logger.error(f"[{correlation_id}] Error checking path uniqueness: {e}", exc_info=True)
            raise
    
    
    async def register_project(
        self,
        project_name: str,
        local_root_path: str,
        git_remote_optional: str | None,
        default_branch: str,
        workspace_profile: str,
        sync_policy: str,
        quality_check_profile: str,
        correlation_id: str,
    ) -> Project:
        """
        Register a new project.
        
        Validates path uniqueness and accessibility before creating.
        Records ProjectRegistered event for audit trail.
        
        Args:
            project_name: Human-readable project name
            local_root_path: Absolute path to project directory
            git_remote_optional: Optional git remote URL
            default_branch: Default git branch (e.g., "main")
            workspace_profile: Workspace configuration profile
            sync_policy: File sync policy (LocalFirst, CloudFirst)
            quality_check_profile: Quality enforcement profile
            correlation_id: Request trace ID
        
        Returns:
            Created Project record
        
        Raises:
            ValueError: If path invalid or duplicate, etc.
            Exception: Database errors
        """
        logger.info(
            f"[{correlation_id}] Registering project: name={project_name}, "
            f"path={local_root_path}"
        )
        
        try:
            # Validate path exists and is accessible
            await self.validate_path(local_root_path, correlation_id)
            
            # Check uniqueness
            if not await self.check_path_unique(local_root_path, correlation_id):
                raise ValueError(f"Project already registered for path: {local_root_path}")
            
            # Generate project ID
            project_id = generate_project_id()
            project_uuid = UUID(project_id.split("_")[1])
            
            # Create project
            project = Project(
                id=project_uuid,
                name=project_name,
                local_root_path=local_root_path,
                git_remote_optional=git_remote_optional,
                default_branch=default_branch,
                workspace_profile=workspace_profile,
                sync_policy=sync_policy,
               quality_check_profile=quality_check_profile,
                created_at=datetime.utcnow(),
            )
            
            self.db.add(project)
            self.db.flush()
            
            # Record event
            await self.event_store.record_event(
                job_id=None,
                event_type="ProjectRegistered",
                payload={
                    "project_id": project_id,
                    "project_name": project_name,
                    "local_root_path": local_root_path,
                    "workspace_profile": workspace_profile,
                },
                correlation_id=correlation_id,
            )
            
            logger.info(f"[{correlation_id}] Project registered: {project_id}")
            return project
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"[{correlation_id}] Error registering project: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    
    async def get_project(
        self,
        project_id: UUID,
        correlation_id: str,
    ) -> Project | None:
        """
        Get project by ID (active only).
        
        Args:
            project_id: Project UUID
            correlation_id: Request trace ID
        
        Returns:
            Project record or None if not found
        """
        try:
            project = self.db.query(Project).filter(
                and_(
                    Project.id == project_id,
                    Project.deleted_at.is_(None),
                )
            ).first()
            
            if project:
                logger.debug(f"[{correlation_id}] Found project: {project_id}")
            else:
                logger.debug(f"[{correlation_id}] Project not found: {project_id}")
            
            return project
        
        except Exception as e:
            logger.error(f"[{correlation_id}] Error getting project: {e}", exc_info=True)
            raise
    
    
    async def list_projects(
        self,
        skip: int = 0,
        limit: int = 100,
        correlation_id: str = "",
    ) -> list[Project]:
        """
        List all active projects.
        
        Args:
            skip: Pagination offset
            limit: Pagination limit
            correlation_id: Request trace ID
        
        Returns:
            List of active projects, ordered by creation DESC
        """
        try:
            projects = self.db.query(Project).filter(
                Project.deleted_at.is_(None)
            ).order_by(
                Project.created_at.desc()
            ).offset(skip).limit(limit).all()
            
            logger.debug(f"[{correlation_id}] Listed {len(projects)} projects")
            return projects
        
        except Exception as e:
            logger.error(f"[{correlation_id}] Error listing projects: {e}", exc_info=True)
            raise
    
    
    async def delete_project(
        self,
        project_id: UUID,
        correlation_id: str,
    ) -> bool:
        """
        Soft delete (archive) a project.
        
        Sets deleted_at timestamp. Data retained for audit.
        Records ProjectDeleted event.
        
        Args:
            project_id: Project to delete
            correlation_id: Request trace ID
        
        Returns:
            True if deleted, False if not found
        
        Raises:
            Exception: Database errors
        """
        logger.info(f"[{correlation_id}] Deleting project: {project_id}")
        
        try:
            project = await self.get_project(project_id, correlation_id)
            
            if not project:
                logger.warning(f"[{correlation_id}] Project not found: {project_id}")
                return False
            
            # Soft delete
            project.deleted_at = datetime.utcnow()
            self.db.flush()
            
            # Record event
            await self.event_store.record_event(
                job_id=None,
                event_type="ProjectDeleted",
                payload={
                    "project_id": str(project_id),
                    "project_name": project.name,
                },
                correlation_id=correlation_id,
            )
            
            logger.info(f"[{correlation_id}] Project deleted: {project_id}")
            return True
        
        except Exception as e:
            logger.error(f"[{correlation_id}] Error deleting project: {e}", exc_info=True)
            self.db.rollback()
            raise


def get_project_registry(
    db: Session,
    event_store: EventStore,
) -> ProjectRegistry:
    """
    Dependency injection factory for ProjectRegistry.
    
    Args:
        db: Database session
        event_store: EventStore instance
    
    Returns:
        ProjectRegistry instance
    """
    return ProjectRegistry(db, event_store)
