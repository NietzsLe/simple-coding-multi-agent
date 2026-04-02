"""
Pydantic models for core domain entities and API contracts.

Shared across: local-control-api, LangGraph, background-service, web-app.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID

from pydantic import BaseModel, Field, computed_field

from .constants import (
    JobState,
    TriggerType,
    WorkspaceProfile,
    QualityCheckProfile,
    SyncPolicy,
    SessionType,
    ApprovalDecision,
)


# ============================================================================
# Project & Registry Models
# ============================================================================

class ProjectMetadata(BaseModel):
    """Project registration metadata."""
    
    project_id: UUID = Field(..., description="Unique project identifier (PRJ_*)")
    project_name: str = Field(..., max_length=255, description="Human-readable project name")
    local_root_path: str = Field(..., description="Absolute filesystem path to project root")
    git_remote_optional: Optional[str] = Field(None, description="Git remote URL (optional)")
    default_branch: str = Field(default="main", description="Default branch for sync")
    workspace_profile: WorkspaceProfile = Field(WorkspaceProfile.DEFAULT)
    sync_policy: SyncPolicy = Field(SyncPolicy.LOCAL_ONLY)
    quality_check_profile: QualityCheckProfile = Field(QualityCheckProfile.STANDARD)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = Field(None, description="Soft delete timestamp")

    class Config:
        from_attributes = True
        json_encoders = {
            UUID: str,
            datetime: lambda v: v.isoformat() if v else None,
        }

    @computed_field
    @property
    def is_active(self) -> bool:
        """Project is active if not soft-deleted."""
        return self.deleted_at is None


class ProjectResponse(BaseModel):
    """API response for project info."""
    
    project_id: str
    project_name: str
    local_root_path: str
    git_remote_optional: Optional[str] = None
    default_branch: str
    workspace_profile: str
    sync_policy: str
    quality_check_profile: str
    created_at: str
    updated_at: str
    is_active: bool


# ============================================================================
# Session Models
# ============================================================================

class SessionInfo(BaseModel):
    """Session (persistent conversation context per project)."""
    
    session_id: UUID = Field(..., description="Unique session identifier (SES_*)")
    project_id: UUID = Field(...)
    session_type: SessionType = Field(SessionType.CHAT)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity_at: datetime = Field(default_factory=datetime.utcnow)
    transcript: List[Dict[str, Any]] = Field(default_factory=list, description="Accumulated chat messages")

    class Config:
        from_attributes = True
        json_encoders = {
            UUID: str,
            datetime: lambda v: v.isoformat() if v else None,
        }

    @computed_field
    @property
    def message_count(self) -> int:
        """Total messages in transcript."""
        return len(self.transcript)


class SessionResponse(BaseModel):
    """API response for session info."""

    session_id: str
    project_id: str
    session_type: str
    created_at: str
    last_activity_at: str
    message_count: int


class ChatMessageResponse(BaseModel):
    """API response for chat message."""

    message_id: str
    job_id: str
    session_id: str
    status: str
    timestamp: str


# ============================================================================
# Job Models
# ============================================================================

class JobMetadata(BaseModel):
    """Structured job metadata (stored as JSONB in DB)."""
    
    trigger_type: TriggerType
    task_goal: Optional[str] = None
    constraints: Dict[str, Any] = Field(default_factory=dict)
    time_budget_minutes: int = Field(30)
    approval_policy: str = Field("high_risk_only")  # high_risk_only, always, never
    current_step: Optional[str] = None
    progress_json: Dict[str, Any] = Field(default_factory=dict)
    error_json: Optional[Dict[str, Any]] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
        }


class JobLifecycleEvent(BaseModel):
    """Job with complete lifecycle info."""
    
    job_id: UUID = Field(..., description="Unique job identifier (JOB_*)")
    project_id: UUID
    session_id: UUID
    correlation_id: UUID = Field(..., description="Trace ID for request chain")
    state: JobState
    metadata: JobMetadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    attempt_count: int = Field(0)

    class Config:
        from_attributes = True
        json_encoders = {
            UUID: str,
            datetime: lambda v: v.isoformat() if v else None,
        }


class JobStatusResponse(BaseModel):
    """API response for job status."""
    
    job_id: str
    project_id: str
    session_id: str
    state: str
    current_step: Optional[str]
    progress: Dict[str, Any]
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None
    attempt_count: int


class ApprovalResponse(BaseModel):
    """API response for approval decision."""

    approval_id: str
    job_id: str
    approval_type: str
    decision: str
    feedback: Optional[str] = None
    modifications: Optional[Dict[str, Any]] = None
    created_at: str


class JobSummary(BaseModel):
    """Compact job summary for history list."""

    job_id: str
    session_id: str
    state: str
    trigger_type: str
    created_at: str
    completed_at: Optional[str] = None


# ============================================================================
# Event Models
# ============================================================================

class NormalizedEvent(BaseModel):
    """Normalized trigger event for LangGraph ingestion."""
    
    event_id: UUID = Field(..., description="Unique event ID for idempotency (EVT_*)")
    job_id: Optional[UUID] = None
    project_id: UUID
    session_id: Optional[UUID] = None
    trigger_type: TriggerType
    correlation_id: UUID = Field(..., description="Request trace ID")
    payload: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    idempotency_key: Optional[str] = None  # For de-duplication

    class Config:
        json_encoders = {
            UUID: str,
            datetime: lambda v: v.isoformat() if v else None,
        }


# ============================================================================
# Checkpoint Models
# ============================================================================

class CheckpointSnapshot(BaseModel):
    """Saved state at semantic boundary for resume-ability."""
    
    checkpoint_id: UUID = Field(..., description="Unique checkpoint ID (CPT_*)")
    job_id: UUID
    node_name: str = Field(..., description="LangGraph node name where checkpoint taken")
    context_summary: Dict[str, Any] = Field(..., description="Context needed for resume")
    artifact_refs: List[str] = Field(default_factory=list, description="References to artifacts created")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_encoders = {
            UUID: str,
            datetime: lambda v: v.isoformat() if v else None,
        }


# ============================================================================
# Approval Models
# ============================================================================

class ApprovalRequest(BaseModel):
    """Request awaiting human decision."""
    
    approval_id: UUID
    job_id: UUID
    project_id: UUID
    approval_type: str = Field(..., description="Type of decision needed")
    description: str = Field(..., description="What needs approval")
    context_json: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None


class ApprovalDecisionPayload(BaseModel):
    """Human decision submission."""
    
    decision: ApprovalDecision
    feedback: Optional[str] = None
    modifications_json: Optional[Dict[str, Any]] = None


# ============================================================================
# API Request/Response Models
# ============================================================================

class RegisterProjectRequest(BaseModel):
    """Register a new local project."""
    
    project_name: str = Field(..., max_length=255)
    local_root_path: str
    git_remote_optional: Optional[str] = None
    default_branch: str = Field(default="main")
    workspace_profile: str = Field(default="default")
    sync_policy: str = Field(default="local_only")
    quality_check_profile: str = Field(default="standard")


class ChatMessageRequest(BaseModel):
    """Send chat message and optionally start job."""
    
    session_id: Optional[str] = None  # If None, create new session
    message_text: str
    context_json: Optional[Dict[str, Any]] = None


class SubmitDecisionRequest(BaseModel):
    """Submit human decision on approval."""
    
    decision: str  # "approved", "approved_with_changes", "rejected", "cancelled"
    feedback: Optional[str] = None
    modifications_json: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """Standard error response."""
    
    code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable message")
    details: Optional[Dict[str, Any]] = None
    correlation_id: str = Field(..., description="Request trace ID")


# ============================================================================
# Validation Helper Models
# ============================================================================

class PathValidationResult(BaseModel):
    """Result of project path validation."""
    
    is_valid: bool
    error_message: Optional[str] = None
    absolute_path: Optional[str] = None
    is_git_repo: bool = False
    git_remote: Optional[str] = None
