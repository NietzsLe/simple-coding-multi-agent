"""
Job management endpoints.

POST   /api/v1/sessions/{session_id}/chat        — Send chat message (creates job)
GET    /api/v1/jobs/{job_id}                     — Get job status
GET    /api/v1/projects/{project_id}/jobs        — Get job history per project
POST   /api/v1/jobs/{job_id}/decision           — Submit human decision
"""

import logging
from uuid import UUID
from typing import Optional

from fastapi import APIRouter, HTTPException, status, Depends

from src.core import (
    JobState, TriggerType, ApprovalType, NormalizedEvent,
    JobStatusResponse, JobSummary, ChatMessageRequest, ChatMessageResponse,
    SubmitDecisionRequest, ApprovalResponse, ErrorResponse,
)
from src.api.dependencies import (
    DbSession, SessionId, JobId, ProjectId, CorrelationId, PaginationParams
)
from src.services import (
    JobCoordinator, get_job_coordinator,
    SessionCoordinator, get_session_coordinator,
    EventStore, get_event_store,
    ProjectRegistry, get_project_registry,
)

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# Send Chat Message (Create Job)
# ============================================================================

@router.post(
    "/sessions/{session_id}/chat",
    response_model=ChatMessageResponse,
    status_code=status.HTTP_201_CREATED,
    responses={404: {"model": ErrorResponse, "description": "Session not found"}},
)
async def send_chat_message(
    session_id: SessionId,
    request: ChatMessageRequest,
    db: DbSession,
    correlation_id: CorrelationId,
    job_coordinator: JobCoordinator = Depends(get_job_coordinator),
    session_coordinator: SessionCoordinator = Depends(get_session_coordinator),
) -> ChatMessageResponse:
    """
    Send chat message to a session.
    
    Delegates to JobCoordinator and SessionCoordinator services.
    Creates a Job with queued state and ChatTaskRequested trigger.
    Appends message to session transcript.
    
    Args:
        session_id: Session to send message to
        request: Chat message with optional context
        db: Database session
        correlation_id: Request trace ID
        job_coordinator: JobCoordinator service
        session_coordinator: SessionCoordinator service
    
    Returns:
        Chat response with job ID for polling status
    
    Raises:
        404: If session not found
    """
    logger.info(f"[{correlation_id}] Chat message received in session {session_id}")
    
    try:
        # Get session
        uuid_str = session_id.split("_")[1]
        session = await session_coordinator.get_session(UUID(uuid_str), correlation_id)
        
        if not session:
            logger.warning(f"[{correlation_id}] Session not found: {session_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session not found: {session_id}",
            )
        
        # Create job via JobCoordinator
        job = await job_coordinator.create_job(
            project_id=session.project_id,
            session_id=session.id,
            trigger_type=TriggerType.CHAT_TASK_REQUESTED,
            trigger_payload={
                "message": request.message_text,
                "context": request.context_json or {},
            },
            correlation_id=correlation_id,
        )
        
        # Append message to transcript via SessionCoordinator
        await session_coordinator.append_message(
            session_id=session.id,
            role="user",
            content=request.message_text,
            context=request.context_json,
            correlation_id=correlation_id,
        )
        
        # Commit all changes
        db.commit()
        
        logger.info(
            f"[{correlation_id}] Chat message processed: job_id=JOB_{job.id}, "
            f"session_id={session_id}"
        )
        
        return ChatMessageResponse(
            message_id=f"EVT_", # TODO: Get actual event ID from EventStore
            job_id=f"JOB_{str(job.id)}",
            session_id=session_id,
            status="queued",
            timestamp=job.created_at.isoformat(),
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{correlation_id}] Error processing chat message: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process chat message",
        )


# ============================================================================
# Get Job Status
# ============================================================================

@router.get(
    "/jobs/{job_id}",
    response_model=JobStatusResponse,
    responses={404: {"model": ErrorResponse, "description": "Job not found"}},
)
async def get_job_status(
    job_id: JobId,
    db: DbSession,
    correlation_id: CorrelationId,
    job_coordinator: JobCoordinator = Depends(get_job_coordinator),
    event_store: EventStore = Depends(get_event_store),
) -> JobStatusResponse:
    """
    Get status of a job.
    
    Delegates to JobCoordinator and EventStore services.
    
    Args:
        job_id: Job ID to query
        db: Database session
        correlation_id: Request trace ID
        job_coordinator: JobCoordinator service
        event_store: EventStore service
    
    Returns:
        Job metadata with current state
    
    Raises:
        404: If job not found
    """
    logger.info(f"[{correlation_id}] Getting job status: {job_id}")
    
    try:
        # Extract UUID from prefixed ID
        uuid_str = job_id.split("_")[1]
        
        job = await job_coordinator.get_job(UUID(uuid_str), correlation_id)
        
        if not job:
            logger.warning(f"[{correlation_id}] Job not found: {job_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job not found: {job_id}",
            )
        
        # Get events for this job
        events = await event_store.get_events_for_job(job.id)
        
        return JobStatusResponse(
            job_id=job_id,
            session_id=f"SES_{str(job.session_id)}",
            project_id=f"PRJ_{str(job.project_id)}",
            state=job.state,
            trigger_type=job.trigger_type,
            correlation_id=job.correlation_id,
            created_at=job.created_at.isoformat(),
            updated_at=job.updated_at.isoformat() if job.updated_at else job.created_at.isoformat(),
            metadata=job.metadata_json or {},
            event_count=len(events),
            is_complete=job.state in [JobState.SUCCEEDED, JobState.FAILED, JobState.CANCELLED],
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{correlation_id}] Error getting job status: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get job status",
        )


# ============================================================================
# List Jobs per Project
# ============================================================================

@router.get(
    "/projects/{project_id}/jobs",
    response_model=list[JobSummary],
)
async def list_project_jobs(
    project_id: ProjectId,
    db: DbSession,
    pagination: PaginationParams,
    correlation_id: CorrelationId,
    job_coordinator: JobCoordinator = Depends(get_job_coordinator),
    project_registry: ProjectRegistry = Depends(get_project_registry),
) -> list[JobSummary]:
    """
    List jobs for a project with pagination.
    
    Delegates to JobCoordinator and ProjectRegistry services.
    
    Args:
        project_id: Project ID to filter jobs
        db: Database session
        pagination: Skip and limit parameters
        correlation_id: Request trace ID
        job_coordinator: JobCoordinator service
        project_registry: ProjectRegistry service
    
    Returns:
        List of job summaries ordered by creation (newest first)
    
    Raises:
        404: If project not found
    """
    skip, limit = pagination
    
    logger.info(
        f"[{correlation_id}] Listing jobs for project {project_id} "
        f"(skip={skip}, limit={limit})"
    )
    
    try:
        # Verify project exists
        uuid_str = project_id.split("_")[1]
        project = await project_registry.get_project(UUID(uuid_str), correlation_id)
        
        if not project:
            logger.warning(f"[{correlation_id}] Project not found: {project_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Project not found: {project_id}",
            )
        
        # List jobs
        jobs = await job_coordinator.list_jobs(
            project_id=project.id,
            skip=skip,
            limit=limit,
            correlation_id=correlation_id,
        )
        
        return [
            JobSummary(
                job_id=f"JOB_{str(j.id)}",
                state=j.state,
                trigger_type=j.trigger_type,
                created_at=j.created_at.isoformat(),
                is_complete=j.state in [JobState.SUCCEEDED, JobState.FAILED, JobState.CANCELLED],
            )
            for j in jobs
        ]
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{correlation_id}] Error listing jobs: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list jobs",
        )


# ============================================================================
# Submit Human Decision
# ============================================================================

@router.post(
    "/jobs/{job_id}/decision",
    response_model=ApprovalResponse,
    responses={404: {"model": ErrorResponse, "description": "Job not found"}},
)
async def submit_job_decision(
    job_id: JobId,
    request: SubmitDecisionRequest,
    db: DbSession,
    correlation_id: CorrelationId,
    job_coordinator: JobCoordinator = Depends(get_job_coordinator),
) -> ApprovalResponse:
    """
    Submit human decision (approve/reject/cancel) for a job.
    
    Delegates to JobCoordinator service.
    Creates Approval record and HumanDecisionSubmitted event.
    
    Args:
        job_id: Job to decide on
        request: Decision details (decision, feedback, modifications)
        db: Database session
        correlation_id: Request trace ID
        job_coordinator: JobCoordinator service
    
    Returns:
        Approval record with decision
    
    Raises:
        404: If job not found
    """
    logger.info(
        f"[{correlation_id}] Decision submitted for job {job_id}: {request.decision}"
    )
    
    try:
        # Extract UUID from prefixed ID
        uuid_str = job_id.split("_")[1]
        
        # Submit decision via JobCoordinator (handles approval creation and state transition)
        approval = await job_coordinator.submit_approval_decision(
            job_id=UUID(uuid_str),
            decision=request.decision,
            feedback=request.feedback,
            modifications=request.modifications,
            correlation_id=correlation_id,
        )
        
        db.commit()  # Commit service changes
        
        logger.info(f"[{correlation_id}] Decision recorded for job {job_id}")
        
        return ApprovalResponse(
            approval_id=f"APR_{str(approval.id)}",
            job_id=job_id,
            approval_type=approval.approval_type,
            decision=request.decision,
            feedback=request.feedback,
            modifications=request.modifications,
            created_at=approval.created_at.isoformat(),
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[{correlation_id}] Error submitting decision: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to submit decision",
        )
