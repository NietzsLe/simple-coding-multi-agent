# Simpler version - rewrite the problematic dependency functions

def get_event_store(db=None):
    if db is None:
        from src.db import get_db_session
        db = get_db_session()
    from src.services import EventStore
    return EventStore(db)

def get_project_registry(db=None, event_store=None):
    if db is None:
        from src.db import get_db_session
        db = get_db_session()
    if event_store is None:
        event_store = get_event_store(db)
    from src.services import ProjectRegistry
    return ProjectRegistry(db, event_store)

def get_session_coordinator(db=None, event_store=None, project_registry=None):
    if db is None:
        from src.db import get_db_session
        db = get_db_session()
    if event_store is None:
        event_store = get_event_store(db)
    if project_registry is None:
        project_registry = get_project_registry(db, event_store)
    from src.services import SessionCoordinator
    return SessionCoordinator(db, event_store, project_registry)

def get_job_coordinator(db=None, event_store=None):
    if db is None:
        from src.db import get_db_session
        db = get_db_session()
    if event_store is None:
        event_store = get_event_store(db)
    from src.services import JobCoordinator
    return JobCoordinator(db, event_store)
