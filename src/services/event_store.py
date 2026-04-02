"""
Event Store service.

Manages immutable event log for audit trail and replay.
Ensures idempotency via event_id uniqueness.
"""

import logging
from datetime import datetime
from uuid import UUID
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from src.core import generate_correlation_id
from src.db.models import Event

logger = logging.getLogger(__name__)


class EventStore:
    """
    Immutable event log for system state reconstruction.
    
    All state changes flow through EventStore for auditability.
    Events are append-only (never deleted, soft-delete only for compliance).
    """
    
    def __init__(self, db: Session):
        """
        Initialize EventStore with database session.
        
        Args:
            db: SQLAlchemy session for persistence
        """
        self.db = db
    
    
    async def record_event(
        self,
        job_id: Optional[UUID],
        event_type: str,
        payload: dict,
        correlation_id: str,
        idempotency_key: Optional[str] = None,
    ) -> Event:
        """
        Record an immutable event.
        
        Args:
            job_id: Job associated with event (nullable for system events)
            event_type: Event type (ChatTaskRequested, HumanDecisionSubmitted, etc.)
            payload: Event data (flexible JSON)
            correlation_id: Request trace ID
            idempotency_key: Optional event_id for ensuring idempotency
        
        Returns:
            Created Event record
        
        Raises:
            ValueError: If event already exists (duplicate idempotency_key)
            Exception: Database errors
        """
        event_id = idempotency_key or generate_correlation_id().replace("COR_", "EVT_")
        
        logger.info(
            f"[{correlation_id}] Recording event: type={event_type}, "
            f"job_id={job_id}, event_id={event_id}"
        )
        
        try:
            # Create event
            event = Event(
                event_id=event_id,
                job_id=job_id,
                event_type=event_type,
                payload_json=payload,
                created_at=datetime.utcnow(),
            )
            
            self.db.add(event)
            self.db.flush()  # Get auto-generated ID
            
            logger.debug(
                f"[{correlation_id}] Event recorded: event_id={event_id}, "
                f"pk={event.id}"
            )
            
            return event
        
        except IntegrityError as e:
            logger.warning(
                f"[{correlation_id}] Duplicate event (idempotent): event_id={event_id}"
            )
            self.db.rollback()
            
            # Fetch existing event
            existing = self.db.query(Event).filter(
                Event.event_id == event_id
            ).first()
            
            if existing:
                return existing
            
            raise ValueError(f"Event already exists: {event_id}") from e
        
        except Exception as e:
            logger.error(
                f"[{correlation_id}] Error recording event: {e}", exc_info=True
            )
            self.db.rollback()
            raise
    
    
    async def get_events_for_job(
        self,
        job_id: UUID,
        limit: int = 100,
    ) -> list[Event]:
        """
        Get all events for a job, ordered by creation.
        
        Args:
            job_id: Job to query
            limit: Maximum events to return
        
        Returns:
            List of events, oldest first
        """
        try:
            events = self.db.query(Event).filter(
                Event.job_id == job_id
            ).order_by(
                Event.created_at.asc()
            ).limit(limit).all()
            
            logger.debug(f"Retrieved {len(events)} events for job {job_id}")
            return events
        
        except Exception as e:
            logger.error(f"Error querying events: {e}", exc_info=True)
            raise
    
    
    async def rebuild_state_from_events(
        self,
        job_id: UUID,
    ) -> dict:
        """
        Reconstruct job state by replaying all events.
        
        Useful for debugging and state verification.
        
        Args:
            job_id: Job to replay
        
        Returns:
            Current state inferred from event log
        """
        events = await self.get_events_for_job(job_id)
        
        state = {
            "job_id": str(job_id),
            "event_count": len(events),
            "events": [
                {
                    "type": e.event_type,
                    "timestamp": e.created_at.isoformat(),
                    "payload": e.payload_json,
                }
                for e in events
            ],
            "reconstructed_at": datetime.utcnow().isoformat(),
        }
        
        logger.debug(f"Reconstructed state for job {job_id}: {len(events)} events")
        return state


def get_event_store(db: Session) -> EventStore:
    """
    Dependency injection factory for EventStore.
    
    Args:
        db: Database session
    
    Returns:
        EventStore instance
    """
    return EventStore(db)
