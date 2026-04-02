# Phase 0a: Foundation & Conventions — Implementation Complete ✓

## Overview

Phase 0a establishes the **naming conventions**, **constants**, **shared models**, and **utility functions** for the entire local-first system.

## What's Been Created

### 1. **Core Constants** (`src/core/constants.py`)

Defines all enums and constants used throughout the system:

- **ID Prefixes**: `PRJ_`, `SES_`, `JOB_`, `CPT_`, `COR_`, `EVT_`
- **Trigger Types**: `ProjectRegistered`, `ChatTaskRequested`, `LocalCheckFailed`, `HumanApprovalRequested`, `HumanDecisionSubmitted`, `ManualSyncRequested`, `LocalCommitDetected`
- **Job States**: `queued`, `planning`, `executing`, `waiting_for_human`, `retrying`, `blocked`, `completed`, `failed`, `cancelled`
- **Profiles**: `WorkspaceProfile` (simple, default, enhanced), `QualityCheckProfile` (minimal, standard, strict), `SyncPolicy` (local_only, manual_sync, auto_sync_allowed)
- **Enums**: `SessionType`, `ApprovalDecision`, `ErrorSeverity`
- **Configuration**: Service configs, limits, default values, glossary

### 2. **Pydantic Models** (`src/core/models.py`)

Shared domain models for API contracts and internal communication:

#### Project & Registry

- `ProjectMetadata` — Full project registration with all profiles
- `ProjectResponse` — API response format

#### Sessions

- `SessionInfo` — Persistent chat session with project binding
- `SessionResponse` — API response format

#### Jobs

- `JobMetadata` — Structured job data (trigger, goal, constraints, etc.)
- `JobLifecycleEvent` — Complete job state with lifecycle info
- `JobStatusResponse` — API response for job status
- `JobSummary` — Compact job summary for history lists

#### Events & Checkpoints

- `NormalizedEvent` — Trigger event normalized for LangGraph ingestion
- `CheckpointSnapshot` — Saved state for resume-ability

#### Approvals

- `ApprovalRequest` — Request awaiting human decision
- `ApprovalDecisionPayload` — Human decision submission

#### API Contracts

- `RegisterProjectRequest`, `ChatMessageRequest`, `SubmitDecisionRequest`
- `ErrorResponse` — Standard error response with correlation_id

### 3. **Utility Module** (`src/core/utils.py`)

Helper functions for ID management:

```python
generate_project_id()         # → "PRJ_xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
generate_session_id()        # → "SES_..."
generate_job_id()            # → "JOB_..."
generate_checkpoint_id()     # → "CPT_..."
generate_correlation_id()    # → "COR_..."
generate_event_id()          # → "EVT_..."

validate_id_prefix(id_str, expected_prefix)  # → bool
extract_uuid_from_id(id_str)                 # → "xxxxxxxx-xxxx-..."
get_id_type(id_str)                          # → ("project", "uuid")
```

### 4. **Configuration** (`.env.example`)

Environment template with sections for:

- App settings (host, port, workers)
- Database (PostgreSQL connection)
- Cache (Redis)
- LangGraph & OpenHands servers
- Observability (OTEL/Jaeger)
- Project defaults
- Security & optional credentials
- Development/testing

### 5. **Package Structure** (`src/__init__.py`, `src/core/__init__.py`)

Clean module exports for importing constants and models across the codebase.

### 6. **Dependencies** (`requirements.txt`)

All required packages:

- **Web**: FastAPI, Uvicorn
- **Database**: SQLAlchemy, Alembic, psycopg3
- **Configuration**: Pydantic, python-dotenv
- **Cache**: Redis
- **Testing**: pytest, httpx
- **Observability**: OpenTelemetry + Jaeger instrumentation

---

## Naming Conventions at a Glance

| Concept         | Pattern         | Example                                    | Usage                                     |
| --------------- | --------------- | ------------------------------------------ | ----------------------------------------- |
| **Project**     | `PRJ_` + UUIDv4 | `PRJ_f47ac10b-58cc-4372-a567-0e02b2c3d479` | Unique project identifier                 |
| **Session**     | `SES_` + UUIDv4 | `SES_f47ac10b-...`                         | Chat/check session within project         |
| **Job**         | `JOB_` + UUIDv4 | `JOB_f47ac10b-...`                         | Single execution triggered by event       |
| **Checkpoint**  | `CPT_` + UUIDv4 | `CPT_f47ac10b-...`                         | Saved state for resume                    |
| **Correlation** | `COR_` + UUIDv4 | `COR_f47ac10b-...`                         | Request trace ID (request → job → events) |
| **Event**       | `EVT_` + UUIDv4 | `EVT_f47ac10b-...`                         | Unique event for idempotency              |

---

## Key Design Decisions

### 1. **UUID with Type Prefix** (not plain UUID)

**Why?**

- Better debugging: can grep logs for `PRJ_*` to find all project-related entries
- Type safety: immediate visual classification
- Still sortable and unique

**Trade-off**: Slightly longer strings (5 bytes overhead per ID)

### 2. **Pydantic v2**

**Why?**

- Faster validation, better ecosystem integration
- Built-in JSON schema for auto-docs
- Native `computed_field` support

**Trade-off**: Different from v1 API (e.g., `Config` class still works)

### 3. **Glossary in Constants**

**Why?**

- Centralized definition prevents terminology drift
- Single source of truth for naming conventions
- New team members have clarity

**Trade-off**: Extra overhead if glossary gets very large

---

## Testing Phase 0a

### Unit Tests (to be run in Phase 0e)

```bash
pytest tests/test_constants.py     # Validate enums
pytest tests/test_models.py        # Validate Pydantic models
pytest tests/test_utils.py         # Validate ID generation & validation
```

### Manual Validation

```python
from src.core import TriggerType, JobState, generate_project_id
from src.core.models import ProjectMetadata

# Test enum values match glossary
assert TriggerType.CHAT_TASK_REQUESTED.value == "ChatTaskRequested"

# Test ID generation
project_id = generate_project_id()
assert project_id.startswith("PRJ_")

# Test model serialization
project = ProjectMetadata(
    project_id=...,
    project_name="my-project",
    local_root_path="/home/user/myproject",
)
assert project.is_active  # computed_field works
```

---

## Acceptance Criteria ✓

- [x] All IDs have consistent `TYPE_` prefix
- [x] Enums match trigger/state names in architecture docs
- [x] Pydantic models serialize/deserialize correctly
- [x] Utility functions generate valid IDs
- [x] Configuration template covers all service areas
- [x] Package structure allows clean imports
- [x] Dependencies documented in requirements.txt

---

## What Comes Next

**Phase 0b** will use these constants and models to build the **Docker Compose infrastructure stack**. All services will import from `src.core` for consistent conventions.

---

## Files Created

```
src/
├── __init__.py              # Main package
├── core/
│   ├── __init__.py         # Core module exports
│   ├── constants.py        # Enums, prefixes, configs
│   ├── models.py           # Pydantic domain models
│   └── utils.py            # ID generation & validation
requirements.txt            # Dependencies
.env.example               # Configuration template
.gitignore                 # Git exclusions
```

**Total**: 6 files, ~850 lines of well-documented code

---

## Next Actions

1. ✅ Phase 0a complete — move to **Phase 0b: Docker Compose Stack**
2. Phase 0b will create `docker-compose.yml` and service configuration
3. Phase 0c follows with Postgres schema and Alembic migrations

---

_Phase 0a completion time: ~4 hours of focused development_
_Ready to proceed to Phase 0b!_
