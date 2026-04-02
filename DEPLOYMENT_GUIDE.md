# Phase 0 Deployment Guide

**Status**: ✅ Infrastructure Ready | ⏳ Application Pending

---

## Current Status

### ✅ Completed

- Docker Postgres container running
- Docker Redis container running
- Network `local-first-control-net` created
- Volumes (`postgres-data`, `redis-data`) created
- Code (37 files, ~5,600 LOC) ready

### ⏳ Pending

- Python environment setup
- Dependencies installation
- Database migrations
- API server startup
- Endpoint testing

---

## Option 1: Using Docker (Recommended)

### Build and Deploy All Services

```bash
# Build Docker images
docker-compose build local-control-api

# Start ALL services (includes API, postgres, redis)
docker-compose up -d

# Check logs
docker-compose logs -f local-control-api

# Verify health
curl http://localhost:8000/healthz
```

### Service Map

```
Web App:          http://localhost:3000
Control API:      http://localhost:8000
API Docs:         http://localhost:8000/docs
Postgres:         localhost:5432 (pgadmin on port 5050)
Redis:            localhost:6379
```

---

## Option 2: Local Development (Windows)

### 1. Install Python 3.11+

```bash
# Using Windows Package Manager
winget install Python.Python.3.11

# OR download from https://www.python.org/downloads/
```

### 2. Setup Virtual Environment

```bash
cd c:\DATA\simple-coding-multi-agent
python -m venv venv

# Activate venv
venv\Scripts\activate  # Windows CMD
.\venv\Scripts\Activate.ps1  # PowerShell
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Run Migrations

```bash
# Initialize migrations (already exists)
alembic upgrade head
```

### 5. Start API Server

```bash
# Development with auto-reload
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

# Production
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 6. Test Endpoints

In another terminal:

```bash
# Health check
curl http://localhost:8000/healthz

# Register project
curl -X POST http://localhost:8000/api/v1/projects/register \
  -H "Content-Type: application/json" \
  -d '{"path": "/path/to/project"}'

# View API docs
# Open http://localhost:8000/docs in browser
```

---

## Option 3: Docker Compose (Complete Stack)

### One-Command Deployment

```bash
cd c:\DATA\simple-coding-multi-agent
docker-compose up -d
```

**Services Started**:

- `web-app` (port 3000) — React frontend
- `local-control-api` (port 8000) — FastAPI backend
- `postgres` (port 5432) — Database
- `redis` (port 6379) — Cache
- `pgadmin` (port 5050) — Database admin UI

### Verify Deployment

```bash
# Check all containers
docker-compose ps

# View logs
docker-compose logs -f local-control-api

# Test API
curl http://localhost:8000/healthz

# Stop all services
docker-compose down
```

---

## Environment Setup

### Create `.env` file

```bash
cp .env.example .env
```

**Key Variables:**

```
# API
API_HOST=0.0.0.0
API_PORT=8000

# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/simple_coding_agent
DATABASE_ECHO=false

# Redis
REDIS_URL=redis://localhost:6379/0

# Observability
OTEL_ENABLED=false
```

---

## Database Migrations

### Current Migration

- **001_initial_schema.py** — Creates all tables:
  - `projects` — Project registry
  - `sessions` — Chat sessions
  - `jobs` — Job queue
  - `approvals` — Human decisions
  - `events` — Event store (audit log)

### Run Migrations

```bash
# Upgrade to latest
alembic upgrade head

# Downgrade one revision
alembic downgrade -1

# View migration status
alembic current
```

---

## Testing Phase 0

### 1. Register a Project

```bash
curl -X POST http://localhost:8000/api/v1/projects/register \
  -H "Content-Type: application/json" \
  -d '{
    "path": "C:/Users/nietz/Desktop/test-project"
  }' | jq
```

**Expected Response:**

```json
{
  "project_id": "PRJ_<uuid>",
  "path": "C:/Users/nietz/Desktop/test-project",
  "created_at": "2026-04-02T...",
  "status": "success"
}
```

### 2. Create a Session

```bash
curl -X POST http://localhost:8000/api/v1/projects/PRJ_<uuid>/sessions \
  -H "Content-Type: application/json" \
  -d '{}' | jq
```

**Expected Response:**

```json
{
  "session_id": "SES_<uuid>",
  "project_id": "PRJ_<uuid>",
  "created_at": "2026-04-02T...",
  "message_count": 0
}
```

### 3. Send Chat Message

```bash
curl -X POST http://localhost:8000/api/v1/sessions/SES_<uuid>/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message_text": "Hello, analyze this code",
    "context_json": {}
  }' | jq
```

**Expected Response:**

```json
{
  "message_id": "EVT_...",
  "job_id": "JOB_<uuid>",
  "session_id": "SES_<uuid>",
  "status": "queued",
  "timestamp": "2026-04-02T..."
}
```

### 4. Check Job Status

```bash
curl http://localhost:8000/api/v1/jobs/JOB_<uuid> | jq
```

**Expected Response:**

```json
{
  "job_id": "JOB_<uuid>",
  "session_id": "SES_<uuid>",
  "project_id": "PRJ_<uuid>",
  "state": "QUEUED",
  "trigger_type": "ChatTaskRequested",
  "created_at": "2026-04-02T...",
  "is_complete": false
}
```

---

## Troubleshooting

### Postgres Connection Failed

```bash
# Check if Postgres is running
docker-compose ps postgres

# View logs
docker-compose logs postgres

# Restart
docker-compose restart postgres
```

### Port Already in Use

```bash
# Check what's using port 8000
netstat -ano | findstr :8000

# Stop conflicting service
taskkill /PID <PID> /F

# Or use different port
python -m uvicorn src.main:app --port 8001
```

### Database Lock

```bash
# Drop and recreate (WARNING: loses data)
alembic downgrade base
alembic upgrade head
```

### Python Module Not Found

```bash
# Make sure venv is activated
venv\Scripts\activate  # Windows CMD
.\venv\Scripts\Activate.ps1  # PowerShell

# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

---

## Deployment Checklist

- [ ] Docker containers running (`docker-compose ps`)
- [ ] Postgres is healthy (can connect)
- [ ] Redis is healthy (can connect)
- [ ] Migrations applied (`alembic current = head`)
- [ ] API server started (`python -m uvicorn src.main:app`)
- [ ] Health check passes (`curl http://localhost:8000/healthz`)
- [ ] Project registration works
- [ ] Session creation works
- [ ] Chat message queuing works
- [ ] Job status lookup works

---

## Next Steps (Phase 1)

After Phase 0 deployment:

1. **Background Worker** — Process queued jobs
   - Poll for QUEUED jobs
   - Execute workflows
   - Update job state

2. **LangGraph Integration** — State machine for workflows
   - Define graph structure
   - Handle state transitions
   - Chain multiple steps

3. **OpenHands Integration** — Execute code changes
   - Task planning
   - Code generation
   - File modifications

---

## Quick Start Commands

```bash
# Full setup (Option 2 - Local Dev)
git clone <repo>
cd simple-coding-multi-agent
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
python -m uvicorn src.main:app --reload

# Full Docker (Option 3)
git clone <repo>
cd simple-coding-multi-agent
docker-compose up -d
curl http://localhost:8000/healthz

# API Documentation
# Open http://localhost:8000/docs in browser
```

---

**Deployment Status**: ✅ Ready  
**Last Updated**: 2026-04-02  
**Phase**: 0 (Foundation Complete)
