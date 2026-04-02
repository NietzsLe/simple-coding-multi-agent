# Core constants for local-first system

from enum import Enum
from typing import Literal

# ============================================================================
# ID Prefixes (UUIDv4 with type prefix for debugging)
# ============================================================================

ID_PREFIX_PROJECT = "PRJ_"
ID_PREFIX_SESSION = "SES_"
ID_PREFIX_JOB = "JOB_"
ID_PREFIX_CHECKPOINT = "CPT_"
ID_PREFIX_CORRELATION = "COR_"
ID_PREFIX_EVENT = "EVT_"

# ============================================================================
# Trigger Types (normalized events)
# ============================================================================

class TriggerType(str, Enum):
    """Normalized trigger event types for job creation and state transitions."""
    
    PROJECT_REGISTERED = "ProjectRegistered"
    CHAT_TASK_REQUESTED = "ChatTaskRequested"
    LOCAL_CHECK_FAILED = "LocalCheckFailed"
    HUMAN_APPROVAL_REQUESTED = "HumanApprovalRequested"
    HUMAN_DECISION_SUBMITTED = "HumanDecisionSubmitted"
    MANUAL_SYNC_REQUESTED = "ManualSyncRequested"
    LOCAL_COMMIT_DETECTED = "LocalCommitDetected"


# ============================================================================
# Job Lifecycle States
# ============================================================================

class JobState(str, Enum):
    """Valid job lifecycle states."""
    
    QUEUED = "queued"
    PLANNING = "planning"
    EXECUTING = "executing"
    WAITING_FOR_HUMAN = "waiting_for_human"
    RETRYING = "retrying"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# ============================================================================
# Project Configuration Profiles
# ============================================================================

class WorkspaceProfile(str, Enum):
    """Workspace execution profile for isolation and resource limits."""
    
    SIMPLE = "simple"          # Minimal isolation, single thread
    DEFAULT = "default"        # Standard isolation, multi-thread OK
    ENHANCED = "enhanced"      # Full isolation, multi-process


class QualityCheckProfile(str, Enum):
    """Quality check automation profile for local checks."""
    
    MINIMAL = "minimal"        # Only syntax checking
    STANDARD = "standard"      # Lint + unit tests
    STRICT = "strict"          # Lint + tests + build + integration tests


class SyncPolicy(str, Enum):
    """Remote sync policy for optional Git sync."""
    
    LOCAL_ONLY = "local_only"                    # No remote sync
    MANUAL_SYNC = "manual_sync"                  # User-requested sync only
    AUTO_SYNC_ALLOWED = "auto_sync_allowed"      # Can push after approval


# ============================================================================
# Session Types
# ============================================================================

class SessionType(str, Enum):
    """Session classification for correlation."""
    
    CHAT = "chat"              # User chat-based session
    AUTO_CHECK = "auto_check"  # Automated quality check session


# ============================================================================
# Approval Types and Decisions
# ============================================================================

class ApprovalType(str, Enum):
    """Types of approval requests for human-in-the-loop workflows."""
    
    CODE_REVIEW = "code_review"             # Requires code review
    SAFETY_CHECK = "safety_check"            # Security/safety review
    EXECUTION_APPROVAL = "execution_approval"  # Approval before execution
    CHANGE_APPROVAL = "change_approval"      # Approval for changes


class ApprovalDecision(str, Enum):
    """Human decision for HITL approval gates."""
    
    APPROVED = "approved"      # Proceed as planned
    APPROVED_WITH_CHANGES = "approved_with_changes"  # Proceed with modifications
    REJECTED = "rejected"      # Reject and cancel
    CANCELLED = "cancelled"    # User cancels job


# ============================================================================
# Error Severity Levels
# ============================================================================

class ErrorSeverity(str, Enum):
    """Severity classification for error handling and recovery."""
    
    TRANSIENT = "transient"           # Automatic retry (network, file lock)
    SESSION_LOSS = "session_loss"     # Recreate worker, resume from checkpoint
    POLICY_RISK = "policy_risk"       # Requires human approval
    LOGIC_FAILURE = "logic_failure"   # Domain error, may need replanning
    UNRECOVERABLE = "unrecoverable"   # Dead-letter


# ============================================================================
# API Response Status Codes
# ============================================================================

class ApiStatusCode(int, Enum):
    """HTTP-like status codes for custom responses."""
    
    OK = 200
    CREATED = 201
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    NOT_FOUND = 404
    CONFLICT = 409
    INTERNAL_ERROR = 500


# ============================================================================
# Service Configuration Keys
# ============================================================================

SERVICE_CONFIG = {
    "db": {
        "pool_size": 10,
        "max_overflow": 20,
        "pool_recycle": 3600,
    },
    "redis": {
        "decode_responses": True,
        "socket_connect_timeout": 5,
        "socket_keepalive": True,
    },
    "retry": {
        "max_attempts": 3,
        "backoff_factor": 2.0,
        "initial_delay_ms": 100,
    },
    "health_check": {
        "db_timeout_ms": 5000,
        "redis_timeout_ms": 5000,
    },
}

# ============================================================================
# Default Values
# ============================================================================

DEFAULT_BRANCH = "main"
DEFAULT_SESSION_TYPE = SessionType.CHAT
DEFAULT_WORKSPACE_PROFILE = WorkspaceProfile.DEFAULT
DEFAULT_QUALITY_CHECK_PROFILE = QualityCheckProfile.STANDARD
DEFAULT_SYNC_POLICY = SyncPolicy.LOCAL_ONLY

# ============================================================================
# Limits & Constraints
# ============================================================================

MAX_PROJECT_NAME_LENGTH = 255
MAX_LOCAL_PATH_LENGTH = 4096
MAX_REQUEST_BODY_SIZE = 1_048_576  # 1 MB
MAX_TRANSCRIPT_ENTRIES_PER_SESSION = 1000
MAX_JOB_HISTORY_LIMIT = 100
DEFAULT_JOB_HISTORY_LIMIT = 20
DEFAULT_TIMEOUT_MINUTES = 30

# ============================================================================
# Glossary (Naming Convention)
# ============================================================================

GLOSSARY = {
    "project_id": "UUID with PRJ_ prefix; globally unique registered project",
    "session_id": "UUID with SES_ prefix; chat/check session within a project",
    "job_id": "UUID with JOB_ prefix; single execution unit triggered by event",
    "checkpoint_id": "UUID with CPT_ prefix; saved state at semantic boundary",
    "correlation_id": "UUID with COR_ prefix; trace ID for request → job → event chain",
    "event_id": "UUID with EVT_ prefix; unique event for idempotent processing",
    "local_root_path": "Absolute filesystem path to project root (unique per project)",
    "trigger_type": "Normalized event type (ProjectRegistered, ChatTaskRequested, ...)",
    "job_state": "Current lifecycle state (queued, planning, executing, ...)",
    "workspace_profile": "Isolation + resource level for execution (simple, default, enhanced)",
    "sync_policy": "Remote Git sync strategy (local_only, manual_sync, auto_sync_allowed)",
    "quality_check_profile": "Automation level for local checks (minimal, standard, strict)",
}
