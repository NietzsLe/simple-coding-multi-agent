"""
Main FastAPI application.

Entry point for the local-first control API.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from src.config import settings
from src.db import init_db, close_db, health_check
from src.core import ErrorResponse
from src.core.utils import generate_correlation_id

# Configure logging
logging.basicConfig(
    level=settings.app_log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# ============================================================================
# Lifespan Events
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    
    # Startup
    logger.info(f"Starting {settings.app_name} in {settings.app_env} mode")
    
    # Initialize database
    try:
        init_db(test=False, echo=settings.database_echo)
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise
    
    # Initialize observability (if enabled)
    if settings.otel_enabled:
        try:
            _init_otel()
            logger.info("Observability initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize observability: {e}")
    
    logger.info(f"✓ {settings.app_name} started on {settings.api_host}:{settings.api_port}")
    
    yield  # Application runs here
    
    # Shutdown
    logger.info("Shutting down...")
    close_db()
    logger.info("✓ Shutdown complete")


def _init_otel():
    """Initialize OpenTelemetry instrumentation."""
    from opentelemetry import trace, metrics
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from opentelemetry.instrumentation.redis import RedisInstrumentor
    
    # Trace exporter
    trace_exporter = OTLPSpanExporter(
        endpoint=settings.otel_exporter_otlp_endpoint
    )
    trace.set_tracer_provider(TracerProvider())
    trace.get_tracer_provider().add_span_processor(
        BatchSpanProcessor(trace_exporter)
    )
    
    # Metrics exporter
    metric_reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(endpoint=settings.otel_exporter_otlp_endpoint)
    )
    metrics.set_meter_provider(MeterProvider(metric_readers=[metric_reader]))
    
    # Instrument frameworks
    FastAPIInstrumentor.instrument_app(app)
    SQLAlchemyInstrumentor().instrument()
    RedisInstrumentor().instrument()


# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Local-first AI coding agent system — control API",
    lifespan=lifespan,
    docs_url="/docs" if settings.app_debug else None,
    redoc_url="/redoc" if settings.app_debug else None,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.app_env == "development" else ["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors with structured response."""
    correlation_id = request.headers.get("X-Correlation-ID", generate_correlation_id())
    
    return JSONResponse(
        status_code=400,
        content={
            "code": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "details": str(exc),
            "correlation_id": correlation_id,
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors."""
    correlation_id = request.headers.get("X-Correlation-ID", generate_correlation_id())
    
    logger.error(f"Unhandled exception [{correlation_id}]: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_ERROR",
            "message": "Internal server error",
            "correlation_id": correlation_id,
        },
    )


# ============================================================================
# Middleware
# ============================================================================

@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    """Add correlation ID to all requests for tracing."""
    correlation_id = request.headers.get("X-Correlation-ID", generate_correlation_id())
    request.state.correlation_id = correlation_id
    
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response


# ============================================================================
# Health Check Endpoint
# ============================================================================

@app.get("/healthz", tags=["health"])
async def healthz():
    """
    Health check endpoint.
    
    Returns the health status of critical services:
    - database: PostgreSQL connectivity
    - cache: Redis connectivity
    """
    db_ok = health_check()
    
    # Check Redis (basic ping)
    redis_ok = False
    try:
        import redis
        r = redis.from_url(settings.redis_url, socket_connect_timeout=5)
        redis_ok = r.ping()
    except Exception as e:
        logger.warning(f"Redis health check failed: {e}")
    
    status = "healthy" if (db_ok and redis_ok) else "unhealthy"
    status_code = 200 if status == "healthy" else 503
    
    return {
        "status": status,
        "service": settings.app_name,
        "environment": settings.app_env,
        "checks": {
            "database": "ok" if db_ok else "error",
            "cache": "ok" if redis_ok else "error",
        },
    }


# ============================================================================
# API Routes
# ============================================================================

# Import and include routers
from src.api.v1 import projects, jobs, sessions

app.include_router(projects.router, prefix="/api/v1", tags=["projects"])
app.include_router(jobs.router, prefix="/api/v1", tags=["jobs"])
app.include_router(sessions.router, prefix="/api/v1", tags=["sessions"])


# ============================================================================
# Root Endpoint
# ============================================================================

@app.get("/", tags=["info"])
async def root():
    """API info endpoint."""
    return {
        "name": settings.app_name,
        "version": "0.1.0",
        "environment": settings.app_env,
        "status": "running",
        "docs": "/docs" if settings.app_debug else None,
    }


# ============================================================================
# Entry Point
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_reload,
        workers=settings.api_workers if not settings.api_reload else 1,
        log_level=settings.app_log_level.lower(),
    )
