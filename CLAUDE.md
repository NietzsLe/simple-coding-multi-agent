# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Quick Start

### Run the control API locally

```bash
# Install dependencies
pip install -r requirements.txt

# Create a .env file (copy from .env.example)
cp .env.example .env

# Start infrastructure (PostgreSQL + Redis) with Docker Compose
docker-compose up -d

# Run the FastAPI server (with auto-reload in development)
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# API available at http://localhost:8000
# Docs at http://localhost:8000/docs (when APP_DEBUG=true)
```

### Run full stack in Docker

```bash
docker-compose up -d
# Control API: http://localhost:8000
# PostgreSQL: localhost:5432
# Redis: localhost:6379
```

### Test the API

```bash
# Manual testing: see tests/test_api_manual.py for curl examples
python tests/test_api_manual.py

# Run pytest
pytest tests/ -v

# Run single test file
pytest tests/test_api_manual.py -v

# Run specific test by name
pytest tests/ -k "test_create_project" -v
```

### Database migrations (if needed)

```bash
# Create migration
alembic revision --autogenerate -m "Add new field"

# Apply migration
alembic upgrade head

# Rollback one migration
alembic downgrade -1
```

## Architecture Overview

### High-Level Design

This is a **local-first AI coding agent system** with a persistent control API and durable job orchestration:

- **UI Layer**: Web app and VS Code extension (chat, job tracking, approval)
- **Control Plane**: FastAPI control API + local task database (PostgreSQL) + Redis queue
- **Execution Plane**: OpenHands agent server + Claude Code runtime (isolated workspaces)
- **Orchestration**: LangGraph for durable state machine and long-running job coordination

### Core Principles

1. **Project-centric**: All chat, jobs, artifacts, and state are tied to a `project_id`. The project registry holds registered local workspaces.
2. **Local-first**: Code changes and checkpoints live in the local workspace; Git remote is optional and only synced on explicit user request.
3. **Durable runtime**: Jobs continue running in background even if the web app or IDE closes. Transcript, job state, and checkpoints survive reboots (via local DB).
4. **Human-in-the-loop**: Sensitive tasks (config changes, remote sync) pause at `waiting_for_human` and resume after user approval.

### System Components

```
┌─────────────────────────────────────────────────────────────────┐
│  FastAPI Control API (Port 8000)                                │
│  ├─ /api/v1/projects (ProjectRegistry)                          │
│  ├─ /api/v1/sessions (SessionCoordinator)                       │
│  └─ /api/v1/jobs (JobCoordinator)                               │
└─────────────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────────────┐
│  Local Persistent State (PostgreSQL)                             │
│  ├─ Project: project_id, name, local_root_path, sync_policy     │
│  ├─ Session: session_id, project_id, transcript, active_job     │
│  ├─ Job: job_id, state, trigger, metadata, approval_status      │
│  ├─ Event: event audit trail (EventStore)                       │
│  └─ Approval: approval records for HITL workflows               │
└─────────────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────────────┐
│  Redis Queue + Cache                                             │
│  └─ Job queue, session cache, transient state                   │
└─────────────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────────────┐
│  LangGraph Control (External)                                    │
│  └─ Durable orchestration, checkpoints, multi-step workflows    │
└─────────────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────────────┐
│  OpenHands Execution Plane                                       │
│  ├─ ACPAgent: agent integration layer                           │
│  ├─ claude-agent-acp: SDK bridge                                │
│  └─ Isolated Workspace: per-job sandbox for code changes        │
└─────────────────────────────────────────────────────────────────┘
           ↓
┌─────────────────────────────────────────────────────────────────┐
│  Local Project Directory (Workspace)                            │
│  └─ Source code, .git, local commits (source of truth)          │
└─────────────────────────────────────────────────────────────────┘
```

### Key Services (in `src/services/`)

**JobCoordinator** (`job_coordinator.py`):
- Creates jobs from triggers (ChatTaskRequested, LocalCheckFailed, HumanApprovalRequested, etc.)
- Manages job state machine: QUEUED → PLANNING → EXECUTING → WAITING_FOR_HUMAN → SUCCEEDED/FAILED/CANCELLED
- Handles approval workflow and resume on human decision
- Replays job history from events

**ProjectRegistry** (`project_registry.py`):
- Registers local projects (workspace paths, sync policies, quality profiles)
- Provides project metadata to API and workers

**SessionCoordinator** (`session_coordinator.py`):
- Manages chat sessions tied to a project
- Maintains transcript and active job references
- Links sessions to human users for context

**EventStore** (`event_store.py`):
- Append-only audit log of all state transitions
- Event sourcing for durability and replay
- Used for debugging, compliance, and state reconstruction

### Job Lifecycle

1. **QUEUED**: Job created from trigger, awaiting worker pickup
2. **PLANNING**: Worker analyzing task and preparing steps
3. **EXECUTING**: Worker actively modifying code or running checks
4. **WAITING_FOR_HUMAN**: Paused for approval (sensitive actions like remote sync or high-risk changes)
5. **RETRYING**: Job restarted after failure or human feedback
6. **BLOCKED**: Unrecoverable error or missing dependency
7. **SUCCEEDED**: Job completed successfully
8. **FAILED**: Job failed after retries
9. **CANCELLED**: User cancelled the job

### Trigger Types

- `ProjectRegistered`: New project added to registry
- `ChatTaskRequested`: User sent chat message requesting work
- `LocalCheckFailed`: Local test/lint runner found issues (auto-triggering auto-fix)
- `HumanApprovalRequested`: Task requires approval before proceeding
- `HumanDecisionSubmitted`: User approved/rejected from web app or IDE
- `ManualSyncRequested`: User explicitly requested remote Git sync
- `LocalCommitDetected`: Change detected in local workspace

## Code Structure

```
src/
├── main.py                 # FastAPI app + lifespan + exception handlers
├── config.py               # Settings from environment (Pydantic)
├── core/
│   ├── constants.py        # Enums: JobState, TriggerType, ApprovalType, etc.
│   ├── models.py           # Pydantic data classes (API contracts)
│   └── utils.py            # Helpers (generate_job_id, correlation_id, etc.)
├── db/
│   ├── models.py           # SQLAlchemy ORM (Project, Session, Job, Event, Approval)
│   └── __init__.py         # DB init, health_check, session management
├── services/
│   ├── job_coordinator.py  # Job creation, state transitions, approval workflow
│   ├── project_registry.py # Project registration and metadata
│   ├── session_coordinator.py # Chat session management
│   └── event_store.py      # Event audit trail
└── api/
    ├── dependencies.py     # FastAPI dependency injection (DB, services)
    └── v1/
        ├── projects.py     # POST/GET /projects (register, list, get)
        ├── sessions.py     # POST/GET /sessions (create, get transcript)
        └── jobs.py         # POST/GET /jobs (create from trigger, get status)

tests/
└── test_api_manual.py      # Manual curl-based API testing guide
```

### Configuration

Settings are loaded from `.env` (see `.env.example`):

- **App**: `APP_ENV`, `APP_DEBUG`, `APP_LOG_LEVEL`
- **API**: `API_HOST`, `API_PORT`, `API_WORKERS`, `API_RELOAD`
- **Database**: `DATABASE_URL`, `DATABASE_ECHO`, connection pooling
- **Redis**: `REDIS_URL`, timeout
- **LangGraph**: `LANGGRAPH_API_URL`, checkpoint interval
- **OpenHands**: `OPENHANDS_SERVER_URL`, workspace base
- **Observability**: `OTEL_ENABLED`, OTLP endpoint
- **Defaults**: `DEFAULT_WORKSPACE_PROFILE`, `DEFAULT_QUALITY_CHECK_PROFILE`, `DEFAULT_SYNC_POLICY`, `DEFAULT_JOB_TIMEOUT_MINUTES`

## Common Development Tasks

### Add a new API endpoint

1. Create handler in `src/api/v1/{resource}.py`
2. Inject dependencies (DB session, services) via `src/api/dependencies.py`
3. Add route to FastAPI router with appropriate tags and responses
4. Include correlation ID from request state for tracing
5. Return structured response (see `src/core/models.py` for examples)

### Modify the database schema

1. Add/change field in `src/db/models.py` (ORM model)
2. Create migration: `alembic revision --autogenerate -m "Describe change"`
3. Apply: `alembic upgrade head`
4. Test with local stack: `docker-compose up -d && python -m uvicorn ...`

### Add a new job trigger type

1. Add enum value to `TriggerType` in `src/core/constants.py`
2. Update `JobCoordinator.create_job()` to handle the new trigger (if special logic needed)
3. Add API endpoint or handler in `src/api/v1/jobs.py` to accept the trigger
4. Document expected trigger payload in Pydantic model in `src/core/models.py`

### Debug a failing job

1. Query the Job record: `SELECT * FROM jobs WHERE id = {job_id}`
2. Check state machine history: `SELECT * FROM events WHERE job_id = {job_id} ORDER BY created_at`
3. Review approval records if `WAITING_FOR_HUMAN`: `SELECT * FROM approvals WHERE job_id = {job_id}`
4. Check logs: `docker-compose logs local-control-api`
5. Replay with test data using `tests/test_api_manual.py`

## Design Patterns

### Event Sourcing

All state changes are recorded as events in the `events` table. The `EventStore` provides:
- Append-only audit trail
- Deterministic replay for durability
- Time-travel debugging

Example: Job state transitions are logged as events, allowing reconstruction of full history.

### Service Locator (via Dependency Injection)

FastAPI's `Depends()` injects services and DB session:
```python
@router.post("/jobs")
async def create_job(
    data: CreateJobRequest,
    db: Session = Depends(get_db),
    coordinator: JobCoordinator = Depends(get_job_coordinator),
):
    return await coordinator.create_job(...)
```

### Structured Logging with Correlation IDs

Every request gets a unique `X-Correlation-ID` header. All logs and errors include it for tracing across services.

### Approval Gate Pattern

Tasks requiring human decision transition to `WAITING_FOR_HUMAN`, then wait for `HumanDecisionSubmitted` trigger to resume. State is durable in DB.

## Observability

- **Logs**: Structured logging with correlation IDs (see `src/main.py`)
- **Tracing**: OpenTelemetry optional (disabled by default in docker-compose for Phase 0)
- **Health checks**: `/healthz` endpoint probes PostgreSQL and Redis
- **Metrics**: FastAPI + SQLAlchemy + Redis instrumentation available when OTEL enabled

## Docker Compose Stack

**Services in `docker-compose.yml`**:
- `local-control-api`: FastAPI server (port 8000)
- `postgres`: PostgreSQL 16 (port 5432)
- `redis`: Redis 7 (port 6379)

**Volumes**: Persistent storage for database and Redis data.

**Networks**: Single `control-net` bridges all services.

**Health checks**: Each service has liveness/readiness checks.

## Testing Strategy

- **Manual testing**: `tests/test_api_manual.py` provides curl examples for all Phase 0 endpoints
- **Pytest**: Use `pytest` for unit tests (add to `tests/` directory)
- **Integration tests**: Spin up local stack with `docker-compose up`, run tests against live API
- **Database rollback**: Tests can use transactions or separate test database (`TEST_DATABASE_URL`)

## Phase 0 Scope

- ✅ Project registration (local workspace path, metadata)
- ✅ Chat sessions per project
- ✅ Job creation from triggers
- ✅ Job state machine and approval workflow
- ✅ Event audit trail
- ✅ Health checks and observability hooks

**Not in Phase 0**:
- LangGraph integration (external, Phase 1+)
- OpenHands worker (external, Phase 1+)
- Web app UI (external, Phase 1+)
- Remote Git sync (Phase 1+)
- VS Code extension (Phase 1+)
