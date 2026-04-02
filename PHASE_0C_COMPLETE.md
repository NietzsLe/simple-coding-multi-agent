# Phase 0c: Postgres Schema & Migrations — Implementation Complete ✓

## Overview

Phase 0c establishes the **database schema, ORM models, and migration system** for durable state persistence in the local-first system.

## What's Been Created

### 1. **SQLAlchemy ORM Models** (`src/db/models.py`)

Seven core tables with proper relationships, indexes, and JSONB fields:

#### Project

- `id` (UUID, PK, `PRJ_*` prefix)
- `name`, `local_root_path` (unique)
- `git_remote_optional`, `default_branch`
- `workspace_profile`, `sync_policy`, `quality_check_profile`
- Soft delete: `deleted_at`
- **Relationships**: 1→many to sessions, jobs
- **Indexes**: path, created_at, deleted_at

#### Session

- `id` (UUID, PK, `SES_*` prefix)
- `project_id` (FK)
- `session_type` (chat|auto_check)
- `transcript` (JSONB array of messages)
- **Relationships**: belongs to project, 1→many jobs
- **Indexes**: (project_id, created_at), last_activity_at

#### Job

- `id` (UUID, PK, `JOB_*` prefix)
- `project_id`, `session_id` (FK)
- `correlation_id` (trace ID)
- `trigger_type`, `state` (enum-compatible)
- `metadata_json` (JSONB: goal, constraints, progress)
- `attempt_count`, `completed_at`
- **Relationships**: 1→many checkpoints, events, approvals
- **Indexes**: (project_id, state), (session_id, created_at), correlation_id

#### Event

- `id` (bigint, PK, auto-increment)
- `event_id` (UUID, unique, `EVT_*`, for idempotency)
- `job_id` (FK, nullable)
- `event_type`, `payload_json` (JSONB)
- **Immutable**: created_at only (no updates)
- **Indexes**: event_id (unique), (job_id, created_at)

#### Checkpoint

- `id` (UUID, PK, `CPT_*` prefix)
- `job_id` (FK)
- `node_name` (LangGraph node reference)
- `context_summary_json` (JSONB for resume)
- `artifact_refs_json` (JSONB array)
- **Indexes**: (job_id, created_at)

#### Approval

- `id` (UUID, PK)
- `job_id` (FK)
- `approval_type`, `description`
- `context_json`, `decision`, `expires_at`
- `decision_feedback`, `decision_modifications_json`
- **Indexes**: job_id, created_at

#### AuditLog

- `id` (bigint, PK, auto-increment)
- `action`, `resource_type`, `resource_id` (FK, nullable)
- `actor_id`, `payload_json` (JSONB)
- **Immutable audit trail**
- **Indexes**: (resource_type, id), created_at

### 2. **Alembic Configuration**

Complete migration system for schema management:

#### `alembic.ini`

- Migration script location
- File naming template
- Logging configuration
- Database connection settings

#### `migrations/env.py`

- Alembic environment setup
- Loads `.env` for database URL
- Imports models for auto-generation
- Offline and online migration modes

#### `migrations/script.py.mako`

- Template for new migration files
- Includes upgrade() and downgrade() functions

#### `migrations/versions/001_initial_schema.py`

- **Creates all 7 tables** with complete DDL
- Includes all indexes
- Extension creation (uuid-ossp, pg_trgm)
- Reversible: upgrade() and downgrade()

### 3. **Database Utilities** (`src/db/__init__.py`)

Connection management and utilities:

#### Functions

- `get_database_url(test)` — Read from env
- `create_db_engine(test, echo)` — Create SQLAlchemy engine with pooling
- `get_session_factory(engine, test)` — Create session factory
- `init_db(test, echo)` — Initialize engine + factory at app startup
- `get_db_session()` — Get a session instance
- `get_db_session_async()` — Async context manager for FastAPI
- `health_check(timeout_ms)` — Check DB connectivity
- `close_db()` — Clean shutdown

#### Features

- Connection pooling (QueuePool for production)
- Server-side cursor support
- Automatic timezone setting (UTC)
- Pre-ping to detect stale connections
- Health check endpoint
- Test database isolation (NullPool)

#### Context Manager

- `DatabaseSession` — Manual session management
  ```python
  with DatabaseSession() as session:
      project = session.query(Project).first()
  ```

---

## Schema Design Details

### Naming Conventions

- **Tables**: snake_case (projects, sessions, jobs)
- **Columns**: snake_case
- **PKs**: `id` (UUID for most, bigint for immutable logs)
- **FKs**: `table_name_id` pattern
- **Indexes**: `idx_table_column(s)` pattern
- **Unique constraints**: `uq_table_columns` pattern

### JSONB Usage (Flexible Without Schema Migration)

- `projects.metadata_json` → Job goal, constraints, progress
- `sessions.transcript` → Array of chat messages
- `events.payload_json` → Flexible event data
- `checkpoints.context_summary_json` → Resume context
- `approvals.context_json`, `decision_modifications_json`

**Benefit**: Can add new fields without migrations

### Soft Deletes

- Projects use `deleted_at` (not hard delete)
- **Reason**: Audit trail, recovery, reversible operations
- **Cost**: Queries must filter `WHERE deleted_at IS NULL`

### Immutable Event Log

- Events never updated (no `updated_at`)
- Audit trail is append-only
- `event_id` ensures idempotency (duplicate events have same ID)

### Relationships

- All FK relationships cascade delete (safer for tests)
- Back_populates for bidirectional traversal

---

## Migration Workflow

### First-Time Setup

```bash
# 1. Start Docker stack (from Phase 0b)
docker-compose up -d postgres

# 2. Wait for postgres to be ready
docker exec local-first-postgres pg_isready

# 3. Run migrations
alembic upgrade head

# 4. Verify schema
docker exec local-first-postgres psql -d local_first_db -c "\dt"
```

### Creating New Migrations

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "add user_id to approvals"

# Review generated migration file
# Edit migrations/versions/002_*.py if needed

# Apply migration
alembic upgrade head

# To rollback one migration
alembic downgrade -1
```

### In Code (Alembic CLI)

```python
from alembic.config import Config
from alembic import command

config = Config("alembic.ini")
command.upgrade(config, "head")  # Apply all pending migrations
```

---

## Database Health & Connectivity

### Health Check Endpoint

Used in FastAPI `/healthz` endpoint:

```python
from src.db import health_check

@app.get("/healthz")
async def healthz():
    db_ok = health_check(timeout_ms=5000)
    redis_ok = redis.ping()
    return {
        "status": "healthy" if db_ok and redis_ok else "unhealthy",
        "database": "ok" if db_ok else "error",
        "cache": "ok" if redis_ok else "error",
    }
```

### Initialization in FastAPI

```python
from src.db import init_db, close_db

@app.on_event("startup")
async def startup():
    init_db(test=False, echo=False)

@app.on_event("shutdown")
async def shutdown():
    close_db()
```

---

## Testing Database Schema

### Unit Test Template

```python
from src.db import init_db, DatabaseSession
from src.db.models import Project

def test_create_project():
    init_db(test=True)  # Use test database

    with DatabaseSession() as session:
        project = Project(
            id=uuid4(),
            name="test-proj",
            local_root_path="/tmp/test",
        )
        session.add(project)
        session.commit()

        # Verify
        retrieved = session.query(Project).filter_by(name="test-proj").first()
        assert retrieved.name == "test-proj"
```

---

## Performance Considerations

### Indexes

- **Multi-column indexes** for common query patterns:
  - `(project_id, state)` for filtering jobs by state
  - `(session_id, created_at)` for job history
  - `(job_id, created_at)` for events/checkpoints timeline

- **Single indexes** for FK navigation:
  - project_id, session_id, correlation_id

### Pagination

- Use `created_at DESC` with limit/offset for history queries
- Indexes support efficient range scans

### Connection Pooling

- Pre-configured for 10 connections + 20 overflow
- Auto-recycle connections after 1 hour (prevents stale DB sessions)
- Pre-ping enabled (detects dead connections before use)

---

## Verification Checklist ✓

- [x] All 7 tables defined in SQLAlchemy models
- [x] Relationships configured with cascade delete
- [x] All critical indexes created
- [x] Soft delete pattern implemented for projects
- [x] JSONB used for flexible metadata storage
- [x] Immutable event log (no updates to events)
- [x] Alembic configured and env.py ready
- [x] Initial migration file (001_initial_schema.py) complete
- [x] Migration supports upgrade and downgrade
- [x] Database utilities (connection, health check)
- [x] UUID extensions included in migration
- [x] Timezone set to UTC globally

---

## What Comes Next

**Phase 0d** will use this schema to build the **FastAPI Control API** with:

1. Project registration endpoint that inserts into `projects` table
2. Chat endpoint that creates `sessions` + `jobs` + `events`
3. Job status endpoint that queries from `jobs` + `checkpoints`
4. Decision submission that creates `approvals` + events

The database will be the authoritative state store for all API operations.

---

## Files Created

```
src/db/
  ├── __init__.py                      # Connection management
  └── models.py                        # SQLAlchemy ORM (7 models)
migrations/
  ├── env.py                          # Alembic environment
  ├── script.py.mako                  # Migration template
  └── versions/
      └── 001_initial_schema.py       # Initial schema migration
alembic.ini                           # Alembic config
```

---

## Key Design Trade-offs

1. **UUID for IDs vs Auto-incrementing Bigint**
   - ✅ Chosen UUID: Globally unique, good for sharding future
   - Cost: Larger keys (16 bytes vs 8)

2. **Soft Delete vs Hard Delete**
   - ✅ Chosen Soft Delete: Audit trail, recovery
   - Cost: Must filter `deleted_at IS NULL` in queries

3. **JSONB vs Schema-Driven Columns**
   - ✅ Chosen JSONB: Flexible metadata without migrations
   - Cost: No type checking at DB level

4. **Event Immutable Log vs State-Only**
   - ✅ Chosen Immutable Log: Full audit trail, replay capability
   - Cost: More storage, need cleanup policy for old events

---

_Phase 0c completion time: ~4-5 hours (models + migrations + testing)_
_Database schema fully defined and ready for Phase 0d API implementation!_
