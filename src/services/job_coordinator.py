"""
Job Coordinator service.

Manages job lifecycle, state machine transitions, and approval workflow.
Coordinates with EventStore, ProjectRegistry, and SessionCoordinator.
"""

import logging
from datetime import datetime
from uuid import UUID
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import and_

from src.core import JobState, TriggerType, ApprovalType, generate_job_id
from src.db.models import Job, Approval, Event as EventModel
from src.services.event_store import EventStore

logger = logging.getLogger(__name__)


class JobCoordinator:
    """
    Manages job execution workflow and state transitions.
    
    Responsibilities:
    - Create jobs from triggers (ChatTaskRequested, etc.)
    - Track job state (QUEUED → RUNNING → WAITING_FOR_APPROVAL → SUCCEEDED/FAILED/CANCELLED)
    - Handle approval workflow
    - Replay job history from events
    """
    
    def __init__(self, db: Session, event_store: EventStore):
        """
        Initialize JobCoordinator.
        
        Args:
            db: SQLAlchemy session
            event_store: EventStore for auditing
        """
        self.db = db
        self.event_store = event_store
    
    
    # ========================================================================
    # Job Creation
    # ========================================================================
    
    async def create_job(
        self,
        project_id: UUID,
        session_id: UUID,
        trigger_type: TriggerType,
        trigger_payload: dict,
        correlation_id: str,
    ) -> Job:
        """
        Create a new job from a trigger.
        
        Initial state is QUEUED, waiting for worker to pick up.
        Records trigger event.
        
        Args:
            project_id: Project owning the job
            session_id: Session triggering the job
            trigger_type: Trigger type (ChatTaskRequested, etc.)
            trigger_payload: Event data
            correlation_id: Request trace ID
        
        Returns:
            Created Job record
        
        Raises:
            Exception: Database errors
        """
        logger.info(
            f"[{correlation_id}] Creating job: project={project_id}, "
            f"trigger={trigger_type.value}"
        )
        
        try:
            # Generate job ID
            job_id = generate_job_id()
            job_uuid = UUID(job_id.split("_")[1])
            
            # Create job
            job = Job(
                id=job_uuid,
                project_id=project_id,
                session_id=session_id,
                correlation_id=correlation_id,
                state=JobState.QUEUED,
                trigger_type=trigger_type,
                metadata_json={
                    "trigger_payload": trigger_payload,
                    "state_transitions": [
                        {
                            "state": JobState.QUEUED.value,
                            "timestamp": datetime.utcnow().isoformat(),
                        }
                    ],
                },
                created_at=datetime.utcnow(),
            )
            
            self.db.add(job)
            self.db.flush()
            
            # Record trigger event
            await self.event_store.record_event(
                job_id=job_uuid,
                event_type=trigger_type.value,
                payload=trigger_payload,
                correlation_id=correlation_id,
            )
            
            logger.info(f"[{correlation_id}] Job created: {job_id}")
            return job
        
        except Exception as e:
            logger.error(f"[{correlation_id}] Error creating job: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    
    # ========================================================================
    # Job State Transitions
    # ========================================================================
    
    async def transition_job_state(
        self,
        job_id: UUID,
        new_state: JobState,
        reason: str | None = None,
        correlation_id: str = "",
    ) -> Job:
        """
        Transition job to a new state.
        
        Validates state machine rules. Records StateTransitioned event.
        
        Args:
            job_id: Job to transition
            new_state: Target state
            reason: Optional reason for transition
            correlation_id: Request trace ID
        
        Returns:
            Updated Job record
        
        Raises:
            ValueError: If transition invalid
            Exception: Database errors
        """
        logger.info(
            f"[{correlation_id}] Transitioning job {job_id}: "
            f"{new_state.value}" + (f" ({reason})" if reason else "")
        )
        
        try:
            job = self.db.query(Job).filter(Job.id == job_id).first()
            if not job:
                raise ValueError(f"Job not found: {job_id}")
            
            # Validate state transition
            self._validate_state_transition(job.state, new_state)
            
            # Update state
            old_state = job.state
            job.state = new_state
            job.updated_at = datetime.utcnow()
            
            # Record transition in metadata
            if job.metadata_json is None:
                job.metadata_json = {}
            
            if "state_transitions" not in job.metadata_json:
                job.metadata_json["state_transitions"] = []
            
            job.metadata_json["state_transitions"].append({
                "from_state": old_state.value,
                "to_state": new_state.value,
                "reason": reason,
                "timestamp": datetime.utcnow().isoformat(),
            })
            
            self.db.flush()
            
            # Record event
            await self.event_store.record_event(
                job_id=job_id,
                event_type="JobStateTransitioned",
                payload={
                    "from_state": old_state.value,
                    "to_state": new_state.value,
                    "reason": reason,
                },
                correlation_id=correlation_id,
            )
            
            logger.info(
                f"[{correlation_id}] Job transitioned: {old_state.value} → {new_state.value}"
            )
            return job
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"[{correlation_id}] Error transitioning job: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    
    def _validate_state_transition(self, current: JobState, target: JobState) -> None:
        """
        Validate job state transition per state machine rules.
        
        State machine:
        - QUEUED → RUNNING, FAILED, CANCELLED
        - RUNNING → WAITING_FOR_APPROVAL, SUCCEEDED, FAILED, CANCELLED
        - WAITING_FOR_APPROVAL → SUCCEEDED, FAILED, CANCELLED
        - SUCCEEDED, FAILED, CANCELLED → (terminal, no transitions)
        
        Args:
            current: Current state
            target: Target state
        
        Raises:
            ValueError: If transition invalid
        """
        valid_transitions = {
            JobState.QUEUED: {JobState.RUNNING, JobState.FAILED, JobState.CANCELLED},
            JobState.RUNNING: {JobState.WAITING_FOR_APPROVAL, JobState.SUCCEEDED, JobState.FAILED, JobState.CANCELLED},
            JobState.WAITING_FOR_APPROVAL: {JobState.SUCCEEDED, JobState.FAILED, JobState.CANCELLED},
            JobState.SUCCEEDED: set(),
            JobState.FAILED: set(),
            JobState.CANCELLED: set(),
        }
        
        if target not in valid_transitions.get(current, set()):
            raise ValueError(
                f"Invalid state transition: {current.value} → {target.value}"
            )
    
    
    # ========================================================================
    # Job Querying
    # ========================================================================
    
    async def get_job(
        self,
        job_id: UUID,
        correlation_id: str = "",
    ) -> Job | None:
        """
        Get job by ID.
        
        Args:
            job_id: Job UUID
            correlation_id: Request trace ID
        
        Returns:
            Job record or None if not found
        """
        try:
            job = self.db.query(Job).filter(Job.id == job_id).first()
            
            if job:
                logger.debug(f"[{correlation_id}] Found job: {job_id}")
            else:
                logger.debug(f"[{correlation_id}] Job not found: {job_id}")
            
            return job
        
        except Exception as e:
            logger.error(f"[{correlation_id}] Error getting job: {e}", exc_info=True)
            raise
    
    
    async def list_jobs(
        self,
        project_id: UUID,
        skip: int = 0,
        limit: int = 100,
        correlation_id: str = "",
    ) -> list[Job]:
        """
        List jobs for a project.
        
        Args:
            project_id: Project to query
            skip: Pagination offset
            limit: Pagination limit
            correlation_id: Request trace ID
        
        Returns:
            List of jobs, ordered by creation DESC
        """
        try:
            jobs = self.db.query(Job).filter(
                Job.project_id == project_id
            ).order_by(
                Job.created_at.desc()
            ).offset(skip).limit(limit).all()
            
            logger.debug(f"[{correlation_id}] Listed {len(jobs)} jobs")
            return jobs
        
        except Exception as e:
            logger.error(f"[{correlation_id}] Error listing jobs: {e}", exc_info=True)
            raise
    
    
    # ========================================================================
    # Approval Workflow
    # ========================================================================
    
    async def request_approval(
        self,
        job_id: UUID,
        approval_type: ApprovalType,
        context: dict | None = None,
        correlation_id: str = "",
    ) -> Approval:
        """
        Request human approval for a job.
        
        Creates Approval record with pending decision.
        Transitions job to WAITING_FOR_APPROVAL.
        
        Args:
            job_id: Job requiring approval
            approval_type: Type of approval (PatchApproval, etc.)
            context: Optional context for human reviewer
            correlation_id: Request trace ID
        
        Returns:
            Created Approval record
        
        Raises:
            ValueError: If job not found
            Exception: Database errors
        """
        logger.info(
            f"[{correlation_id}] Requesting approval for job {job_id}: "
            f"type={approval_type.value}"
        )
        
        try:
            job = await self.get_job(job_id, correlation_id)
            if not job:
                raise ValueError(f"Job not found: {job_id}")
            
            # Transition to WAITING_FOR_APPROVAL
            await self.transition_job_state(
                job_id,
                JobState.WAITING_FOR_APPROVAL,
                "Human approval requested",
                correlation_id,
            )
            
            # Create approval record
            approval = Approval(
                id=UUID(generate_job_id().split("_")[1]),
                job_id=job_id,
                approval_type=approval_type,
                decision=None,  # Pending
                feedback=None,
                modifications=None,
                expires_at=None,
                created_at=datetime.utcnow(),
            )
            
            self.db.add(approval)
            self.db.flush()
            
            # Record event
            await self.event_store.record_event(
                job_id=job_id,
                event_type="ApprovalRequested",
                payload={
                    "approval_type": approval_type.value,
                    "context": context or {},
                },
                correlation_id=correlation_id,
            )
            
            logger.info(f"[{correlation_id}] Approval requested for job {job_id}")
            return approval
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"[{correlation_id}] Error requesting approval: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    
    async def submit_approval_decision(
        self,
        job_id: UUID,
        decision: str,
        feedback: str | None = None,
        modifications: dict | None = None,
        correlation_id: str = "",
    ) -> Approval:
        """
        Submit human decision on approval.
        
        Updates Approval with decision.
        Transitions job based on decision (SUCCEEDED/FAILED/CANCELLED).
        
        Args:
            job_id: Job to decide on
            decision: "approved", "rejected", or "cancelled"
            feedback: Optional human feedback
            modifications: Optional requested modifications
            correlation_id: Request trace ID
        
        Returns:
            Updated Approval record
        
        Raises:
            ValueError: If job/approval not found
            Exception: Database errors
        """
        logger.info(
            f"[{correlation_id}] Submitting approval decision for job {job_id}: "
            f"decision={decision}"
        )
        
        try:
            # Get approval
            approval = self.db.query(Approval).filter(
                Approval.job_id == job_id
            ).first()
            
            if not approval:
                raise ValueError(f"Approval not found for job {job_id}")
            
            # Update approval
            approval.decision = decision
            approval.feedback = feedback
            approval.modifications = modifications
            approval.updated_at = datetime.utcnow()
            
            self.db.flush()
            
            # Transition job based on decision
            if decision == "approved":
                target_state = JobState.SUCCEEDED
                reason = "Approved by human"
            elif decision == "rejected":
                target_state = JobState.FAILED
                reason = "Rejected by human"
            elif decision == "cancelled":
                target_state = JobState.CANCELLED
                reason = "Cancelled by human"
            else:
                raise ValueError(f"Invalid decision: {decision}")
            
            await self.transition_job_state(job_id, target_state, reason, correlation_id)
            
            # Record event
            await self.event_store.record_event(
                job_id=job_id,
                event_type="ApprovalDecisionSubmitted",
                payload={
                    "decision": decision,
                    "feedback": feedback,
                    "modifications": modifications,
                },
                correlation_id=correlation_id,
            )
            
            logger.info(
                f"[{correlation_id}] Approval decision submitted: {decision}"
            )
            return approval
        
        except ValueError:
            raise
        except Exception as e:
            logger.error(
                f"[{correlation_id}] Error submitting approval decision: {e}",
                exc_info=True,
            )
            self.db.rollback()
            raise


def get_job_coordinator(
    db: Session,
    event_store: EventStore,
) -> JobCoordinator:
    """
    Dependency injection factory for JobCoordinator.
    
    Args:
        db: Database session
        event_store: EventStore instance
    
    Returns:
        JobCoordinator instance
    """
    return JobCoordinator(db, event_store)
