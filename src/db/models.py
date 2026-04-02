"""
SQLAlchemy ORM models for local-first system.

Mapped to Postgres schema with JSONB fields for flexible metadata,
soft deletes, and audit timestamps.
"""

from datetime import datetime
from uuid import UUID
from sqlalchemy import (
    Column, String, Text, DateTime, UUID as SQLUUID, ForeignKey, 
    Index, Table, Integer, Boolean, Enum, func
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import enum

from src.core.constants import JobState, TriggerType, WorkspaceProfile, QualityCheckProfile, SyncPolicy

Base = declarative_base()


class Project(Base):
    """Project registration metadata."""
    
    __tablename__ = "projects"
    
    id = Column(SQLUUID(as_uuid=True), primary_key=True, doc="Project ID (PRJ_*)")
    name = Column(String(255), nullable=False, doc="Human-readable project name")
    local_root_path = Column(String(4096), nullable=False, unique=True, doc="Absolute project path")
    git_remote_optional = Column(String(2048), nullable=True, doc="Optional Git remote URL")
    default_branch = Column(String(255), nullable=False, default="main")
    workspace_profile = Column(
        String(50), 
        nullable=False, 
        default=WorkspaceProfile.DEFAULT.value,
        doc="Execution profile"
    )
    sync_policy = Column(
        String(50),
        nullable=False,
        default=SyncPolicy.LOCAL_ONLY.value,
        doc="Remote sync strategy"
    )
    quality_check_profile = Column(
        String(50),
        nullable=False,
        default=QualityCheckProfile.STANDARD.value,
        doc="Quality check automation level"
    )
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True, doc="Soft delete timestamp")
    
    # Relationships
    sessions = relationship("Session", back_populates="project", cascade="all, delete-orphan")
    jobs = relationship("Job", back_populates="project", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_projects_local_root_path", "local_root_path"),
        Index("idx_projects_created_at", "created_at"),
        Index("idx_projects_deleted_at", "deleted_at"),
    )
    
    def __repr__(self) -> str:
        return f"<Project(id={self.id}, name={self.name}, path={self.local_root_path})>"


class Session(Base):
    """Chat or check session within a project."""
    
    __tablename__ = "sessions"
    
    id = Column(SQLUUID(as_uuid=True), primary_key=True, doc="Session ID (SES_*)")
    project_id = Column(SQLUUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    session_type = Column(String(50), nullable=False, default="chat", doc="chat|auto_check")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_activity_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    transcript = Column(JSONB, nullable=False, default=list, doc="Array of chat messages")
    
    # Relationships
    project = relationship("Project", back_populates="sessions")
    jobs = relationship("Job", back_populates="session", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_sessions_project_id_created_at", "project_id", "created_at"),
        Index("idx_sessions_last_activity_at", "last_activity_at"),
    )
    
    def __repr__(self) -> str:
        return f"<Session(id={self.id}, project_id={self.project_id})>"


class Job(Base):
    """Execution job with lifecycle state."""
    
    __tablename__ = "jobs"
    
    id = Column(SQLUUID(as_uuid=True), primary_key=True, doc="Job ID (JOB_*)")
    project_id = Column(SQLUUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    session_id = Column(SQLUUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False)
    correlation_id = Column(SQLUUID(as_uuid=True), nullable=False, doc="Request trace ID (COR_*)")
    trigger_type = Column(String(50), nullable=False, doc="Event type that triggered job")
    state = Column(
        String(50),
        nullable=False,
        default=JobState.QUEUED.value,
        doc="Current lifecycle state"
    )
    metadata_json = Column(JSONB, nullable=False, default=dict, doc="Job metadata (goal, constraints, etc)")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    attempt_count = Column(Integer, nullable=False, default=0)
    
    # Relationships
    project = relationship("Project", back_populates="jobs")
    session = relationship("Session", back_populates="jobs")
    checkpoints = relationship("Checkpoint", back_populates="job", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="job", cascade="all, delete-orphan")
    approvals = relationship("Approval", back_populates="job", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index("idx_jobs_project_id_state", "project_id", "state"),
        Index("idx_jobs_session_id_created_at", "session_id", "created_at"),
        Index("idx_jobs_correlation_id", "correlation_id"),
        Index("idx_jobs_state", "state"),
    )
    
    def __repr__(self) -> str:
        return f"<Job(id={self.id}, state={self.state})>"


class Event(Base):
    """Immutable event log for audit and replay."""
    
    __tablename__ = "events"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(SQLUUID(as_uuid=True), nullable=False, unique=True, doc="Unique event ID (EVT_*)")
    job_id = Column(SQLUUID(as_uuid=True), ForeignKey("jobs.id"), nullable=True)
    event_type = Column(String(50), nullable=False, doc="Normalized trigger type")
    payload_json = Column(JSONB, nullable=False, default=dict, doc="Event data")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    job = relationship("Job", back_populates="events")
    
    # Indexes
    __table_args__ = (
        Index("idx_events_event_id", "event_id"),
        Index("idx_events_job_id_created_at", "job_id", "created_at"),
        Index("idx_events_created_at", "created_at"),
    )
    
    def __repr__(self) -> str:
        return f"<Event(event_id={self.event_id}, type={self.event_type})>"


class Checkpoint(Base):
    """Saved state at semantic boundary for resume."""
    
    __tablename__ = "checkpoints"
    
    id = Column(SQLUUID(as_uuid=True), primary_key=True, doc="Checkpoint ID (CPT_*)")
    job_id = Column(SQLUUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False)
    node_name = Column(String(255), nullable=False, doc="LangGraph node name")
    context_summary_json = Column(JSONB, nullable=False, doc="Context for resume")
    artifact_refs_json = Column(JSONB, nullable=False, default=list, doc="Artifact references")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    job = relationship("Job", back_populates="checkpoints")
    
    # Indexes
    __table_args__ = (
        Index("idx_checkpoints_job_id_created_at", "job_id", "created_at"),
    )
    
    def __repr__(self) -> str:
        return f"<Checkpoint(id={self.id}, job_id={self.job_id}, node={self.node_name})>"


class Approval(Base):
    """Human approval request in HITL flow."""
    
    __tablename__ = "approvals"
    
    id = Column(SQLUUID(as_uuid=True), primary_key=True)
    job_id = Column(SQLUUID(as_uuid=True), ForeignKey("jobs.id"), nullable=False)
    approval_type = Column(String(255), nullable=False, doc="Type of decision needed")
    description = Column(Text, nullable=False, doc="What needs approval")
    context_json = Column(JSONB, nullable=False, default=dict)
    decision = Column(String(50), nullable=True, doc="approved|rejected|cancelled|approved_with_changes")
    decision_feedback = Column(Text, nullable=True)
    decision_modifications_json = Column(JSONB, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
    
    # Relationships
    job = relationship("Job", back_populates="approvals")
    
    # Indexes
    __table_args__ = (
        Index("idx_approvals_job_id", "job_id"),
        Index("idx_approvals_created_at", "created_at"),
    )
    
    def __repr__(self) -> str:
        return f"<Approval(id={self.id}, job_id={self.job_id}, type={self.approval_type})>"


class AuditLog(Base):
    """Audit trail for compliance and debugging."""
    
    __tablename__ = "audit_log"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    action = Column(String(255), nullable=False, doc="What action was performed")
    resource_type = Column(String(50), nullable=False, doc="Type of resource affected")
    resource_id = Column(SQLUUID(as_uuid=True), nullable=True, doc="ID of affected resource")
    actor_id = Column(String(255), nullable=True, doc="Who performed the action")
    payload_json = Column(JSONB, nullable=False, default=dict)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index("idx_audit_log_resource_type_id", "resource_type", "resource_id"),
        Index("idx_audit_log_created_at", "created_at"),
    )
    
    def __repr__(self) -> str:
        return f"<AuditLog(action={self.action}, resource={self.resource_id})>"
