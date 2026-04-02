"""
Utility functions for ID generation, validation, and common operations.
"""

from uuid import uuid4
from typing import Tuple

from .constants import (
    ID_PREFIX_PROJECT,
    ID_PREFIX_SESSION,
    ID_PREFIX_JOB,
    ID_PREFIX_CHECKPOINT,
    ID_PREFIX_CORRELATION,
    ID_PREFIX_EVENT,
)


def generate_project_id() -> str:
    """Generate a unique project ID with PRJ_ prefix."""
    return f"{ID_PREFIX_PROJECT}{uuid4()}"


def generate_session_id() -> str:
    """Generate a unique session ID with SES_ prefix."""
    return f"{ID_PREFIX_SESSION}{uuid4()}"


def generate_job_id() -> str:
    """Generate a unique job ID with JOB_ prefix."""
    return f"{ID_PREFIX_JOB}{uuid4()}"


def generate_checkpoint_id() -> str:
    """Generate a unique checkpoint ID with CPT_ prefix."""
    return f"{ID_PREFIX_CHECKPOINT}{uuid4()}"


def generate_correlation_id() -> str:
    """Generate a unique correlation ID with COR_ prefix for request tracing."""
    return f"{ID_PREFIX_CORRELATION}{uuid4()}"


def generate_event_id() -> str:
    """Generate a unique event ID with EVT_ prefix for idempotency."""
    return f"{ID_PREFIX_EVENT}{uuid4()}"


def validate_id_prefix(id_str: str, expected_prefix: str) -> bool:
    """
    Validate that an ID has the correct prefix.
    
    Args:
        id_str: Full ID string (e.g., "PRJ_123e4567-e89b-12d3-a456-426614174000")
        expected_prefix: Expected prefix (e.g., "PRJ_")
    
    Returns:
        True if ID has correct prefix and valid UUID part
    """
    if not id_str.startswith(expected_prefix):
        return False
    
    # Extract UUID part and validate
    uuid_part = id_str[len(expected_prefix):]
    try:
        # Try parsing as UUID
        from uuid import UUID
        UUID(uuid_part)
        return True
    except (ValueError, AttributeError):
        return False


def extract_uuid_from_id(id_str: str) -> str:
    """
    Extract the UUID part from a prefixed ID.
    
    Args:
        id_str: Full ID string (e.g., "PRJ_123e4567-e89b-12d3-a456-426614174000")
    
    Returns:
        UUID string without prefix
    """
    # Remove any known prefix
    for prefix in [ID_PREFIX_PROJECT, ID_PREFIX_SESSION, ID_PREFIX_JOB, 
                   ID_PREFIX_CHECKPOINT, ID_PREFIX_CORRELATION, ID_PREFIX_EVENT]:
        if id_str.startswith(prefix):
            return id_str[len(prefix):]
    return id_str


def get_id_type(id_str: str) -> Tuple[str, str]:
    """
    Identify the type and UUID of a prefixed ID.
    
    Returns:
        Tuple of (id_type: str, uuid: str)
        Examples: ("project", "123e4567-..."), ("session", "456e7890-...")
    """
    prefixes = {
        ID_PREFIX_PROJECT: "project",
        ID_PREFIX_SESSION: "session",
        ID_PREFIX_JOB: "job",
        ID_PREFIX_CHECKPOINT: "checkpoint",
        ID_PREFIX_CORRELATION: "correlation",
        ID_PREFIX_EVENT: "event",
    }
    
    for prefix, id_type in prefixes.items():
        if id_str.startswith(prefix):
            uuid = extract_uuid_from_id(id_str)
            return (id_type, uuid)
    
    return ("unknown", id_str)
