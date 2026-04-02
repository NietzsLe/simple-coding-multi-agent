"""
Database utilities and connection management.
"""

import os
from typing import AsyncGenerator
from sqlalchemy import create_engine, pool, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool

from src.core.constants import SERVICE_CONFIG


def get_database_url(test: bool = False) -> str:
    """Get database URL from environment."""
    if test:
        return os.getenv(
            "TEST_DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/local_first_test_db"
        )
    return os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/local_first_db"
    )


def create_db_engine(test: bool = False, echo: bool = False):
    """Create SQLAlchemy engine with connection pooling."""
    database_url = get_database_url(test=test)
    
    # Use different pool configuration for production vs test
    kwargs = {
        "echo": echo,
        "pool_size": SERVICE_CONFIG["db"]["pool_size"],
        "max_overflow": SERVICE_CONFIG["db"]["max_overflow"],
        "pool_recycle": SERVICE_CONFIG["db"]["pool_recycle"],
        "pool_pre_ping": True,  # Test connections before using
    }
    
    if test:
        # Use NullPool for tests to avoid connection reuse
        kwargs["poolclass"] = pool.NullPool
    else:
        kwargs["poolclass"] = QueuePool
    
    engine = create_engine(database_url, **kwargs)
    
    # Event listeners
    @event.listens_for(engine, "connect")
    def receive_connect(dbapi_conn, connection_record):
        """Enable server-side cursor on connect."""
        cursor = dbapi_conn.cursor()
        # Set session timezone
        cursor.execute("SET timezone = 'UTC'")
        cursor.close()
    
    return engine


def get_session_factory(engine=None, test: bool = False):
    """Create a session factory."""
    if engine is None:
        engine = create_db_engine(test=test)
    
    return sessionmaker(
        bind=engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )


# Global instances (to be created at app startup)
db_engine = None
SessionLocal = None


def init_db(test: bool = False, echo: bool = False):
    """Initialize database engine and session factory."""
    global db_engine, SessionLocal

    db_engine = create_db_engine(test=test, echo=echo)
    SessionLocal = get_session_factory(engine=db_engine, test=test)

    # Create all tables if they don't exist
    from src.db.models import Base
    Base.metadata.create_all(bind=db_engine)

    return db_engine, SessionLocal


def get_db_session() -> Session:
    """Get a database session."""
    if SessionLocal is None:
        raise RuntimeError("Database not initialized. Call init_db() first.")
    
    return SessionLocal()


async def get_db_session_async() -> AsyncGenerator[Session, None]:
    """Async context manager for database session."""
    session = get_db_session()
    try:
        yield session
    finally:
        session.close()


def health_check(timeout_ms: int = 5000) -> bool:
    """
    Check database connectivity and health.
    
    Args:
        timeout_ms: Timeout in milliseconds
    
    Returns:
        True if healthy, False otherwise
    """
    if db_engine is None:
        return False
    
    try:
        from sqlalchemy import text
        from sqlalchemy.pool import Pool
        
        # Get a connection from the pool with timeout
        with db_engine.connect() as connection:
            # Execute a simple query
            result = connection.execute(text("SELECT 1"))
            return result.scalar() == 1
    except Exception as e:
        print(f"Database health check failed: {e}")
        return False


def close_db():
    """Close database engine."""
    global db_engine, SessionLocal
    
    if db_engine is not None:
        db_engine.dispose()
        db_engine = None
        SessionLocal = None


# Context manager for manual session management
class DatabaseSession:
    """Context manager for database sessions."""
    
    def __init__(self):
        self.session = None
    
    def __enter__(self) -> Session:
        self.session = get_db_session()
        return self.session
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            self.session.close()
        return False
