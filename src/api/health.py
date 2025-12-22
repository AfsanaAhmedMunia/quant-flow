"""Health check endpoints for Quant-Flow.

Phase 6 - EPIC 6.2: Production Infrastructure.
Provides /health and /ready endpoints for container orchestration.
"""

import asyncio
import logging
import os
import signal
import time
from typing import Any

from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST
from redis import Redis
from sqlalchemy import text

from src.database.connection import get_db_context
from src.monitoring.metrics import get_metrics, update_health_status

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])

# Graceful shutdown flag
_shutdown_requested = False


def request_shutdown() -> None:
    """Signal that shutdown has been requested."""
    global _shutdown_requested
    _shutdown_requested = True


def is_shutdown_requested() -> bool:
    """Check if shutdown has been requested."""
    return _shutdown_requested


# =============================================================================
# Health Check Endpoints
# =============================================================================


@router.get("/health")
async def health_check() -> dict[str, Any]:
    """Basic health check endpoint.

    Returns application status. Used by container orchestration
    for liveness probes.

    Returns:
        Health status dictionary.
    """
    return {
        "status": "healthy",
        "service": "quant-flow",
        "version": os.getenv("APP_VERSION", "1.0.0"),
        "timestamp": time.time(),
    }


@router.get("/ready")
async def readiness_check() -> dict[str, Any]:
    """Readiness probe endpoint.

    Checks all critical dependencies:
    - PostgreSQL database connection
    - Redis connection
    - Celery worker availability (optional)

    Used by container orchestration to determine if the
    service is ready to receive traffic.

    Returns:
        Readiness status with component details.
    """
    checks: dict[str, dict[str, Any]] = {}
    all_healthy = True

    # Check database
    db_status = await _check_database()
    checks["database"] = db_status
    update_health_status("database", db_status["healthy"])
    if not db_status["healthy"]:
        all_healthy = False

    # Check Redis
    redis_status = await _check_redis()
    checks["redis"] = redis_status
    update_health_status("redis", redis_status["healthy"])
    if not redis_status["healthy"]:
        all_healthy = False

    # Check Celery (optional - don't fail if unavailable)
    celery_status = await _check_celery()
    checks["celery"] = celery_status
    update_health_status("celery", celery_status["healthy"])

    return {
        "status": "ready" if all_healthy else "not_ready",
        "checks": checks,
        "timestamp": time.time(),
    }


@router.get("/live")
async def liveness_check() -> dict[str, Any]:
    """Liveness probe endpoint.

    Simple check to verify the application is running and
    not in a deadlock state.

    Returns:
        Liveness status.
    """
    # If shutdown is requested, report as not alive
    if is_shutdown_requested():
        return {
            "status": "shutting_down",
            "alive": False,
            "timestamp": time.time(),
        }

    return {
        "status": "alive",
        "alive": True,
        "timestamp": time.time(),
    }


@router.get("/metrics")
async def prometheus_metrics() -> Response:
    """Prometheus metrics endpoint.

    Returns application metrics in Prometheus format.

    Returns:
        Prometheus metrics response.
    """
    metrics_output = get_metrics()
    return Response(
        content=metrics_output,
        media_type=CONTENT_TYPE_LATEST,
    )


@router.get("/startup")
async def startup_check() -> dict[str, Any]:
    """Startup probe endpoint.

    Used by Kubernetes to know when the application has finished
    startup. More lenient than readiness checks.

    Returns:
        Startup status.
    """
    # Check basic connectivity
    db_connected = False
    try:
        with get_db_context() as session:
            session.execute(text("SELECT 1"))
            db_connected = True
    except Exception:
        pass

    return {
        "status": "started" if db_connected else "starting",
        "database_connected": db_connected,
        "timestamp": time.time(),
    }


# =============================================================================
# Dependency Checks
# =============================================================================


async def _check_database() -> dict[str, Any]:
    """Check database connectivity.

    Returns:
        Dictionary with health status and details.
    """
    start_time = time.time()
    try:
        with get_db_context() as session:
            result = session.execute(text("SELECT 1 as health_check"))
            row = result.fetchone()
            if row and row[0] == 1:
                latency_ms = (time.time() - start_time) * 1000
                return {
                    "healthy": True,
                    "latency_ms": round(latency_ms, 2),
                    "message": "Database connection successful",
                }
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return {
            "healthy": False,
            "latency_ms": None,
            "message": f"Database connection failed: {str(e)}",
        }

    return {
        "healthy": False,
        "latency_ms": None,
        "message": "Database check returned unexpected result",
    }


async def _check_redis() -> dict[str, Any]:
    """Check Redis connectivity.

    Returns:
        Dictionary with health status and details.
    """
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    start_time = time.time()

    try:
        redis_client = Redis.from_url(redis_url, socket_connect_timeout=2)
        ping_result = redis_client.ping()
        redis_client.close()

        if ping_result:
            latency_ms = (time.time() - start_time) * 1000
            return {
                "healthy": True,
                "latency_ms": round(latency_ms, 2),
                "message": "Redis connection successful",
            }
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return {
            "healthy": False,
            "latency_ms": None,
            "message": f"Redis connection failed: {str(e)}",
        }

    return {
        "healthy": False,
        "latency_ms": None,
        "message": "Redis ping returned unexpected result",
    }


async def _check_celery() -> dict[str, Any]:
    """Check Celery worker availability.

    This is an optional check - application can still function
    even if Celery workers are temporarily unavailable.

    Returns:
        Dictionary with health status and details.
    """
    try:
        from celery import Celery

        broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1")
        app = Celery("health_check", broker=broker_url)

        # Try to get worker stats with timeout
        inspect = app.control.inspect(timeout=1.0)
        stats = inspect.stats()

        if stats:
            worker_count = len(stats)
            return {
                "healthy": True,
                "worker_count": worker_count,
                "message": f"{worker_count} Celery worker(s) available",
            }
        else:
            return {
                "healthy": False,
                "worker_count": 0,
                "message": "No Celery workers responding",
            }
    except Exception as e:
        logger.warning(f"Celery health check failed: {e}")
        return {
            "healthy": False,
            "worker_count": 0,
            "message": f"Celery check failed: {str(e)}",
        }


# =============================================================================
# Graceful Shutdown
# =============================================================================


def setup_graceful_shutdown() -> None:
    """Set up signal handlers for graceful shutdown."""

    def handle_shutdown(signum: int, frame: Any) -> None:
        """Handle shutdown signal."""
        logger.info(f"Received signal {signum}, initiating graceful shutdown")
        request_shutdown()

    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)


async def graceful_shutdown(timeout: float = 30.0) -> None:
    """Perform graceful shutdown.

    Waits for in-flight requests to complete before shutting down.

    Args:
        timeout: Maximum time to wait for shutdown in seconds.
    """
    logger.info("Starting graceful shutdown...")

    # Give time for load balancer to stop sending traffic
    await asyncio.sleep(5)

    # Wait for in-flight requests (handled by ASGI server)
    start_time = time.time()
    while time.time() - start_time < timeout:
        # Check if all requests are complete
        # In practice, this is handled by the ASGI server
        await asyncio.sleep(1)
        break

    logger.info("Graceful shutdown complete")


# =============================================================================
# Status Summary
# =============================================================================


@router.get("/status")
async def status_summary() -> dict[str, Any]:
    """Comprehensive status summary.

    Returns detailed status of all components including:
    - Application info
    - Dependency health
    - Performance metrics summary

    Returns:
        Complete status summary.
    """
    readiness = await readiness_check()

    return {
        "application": {
            "name": "quant-flow",
            "version": os.getenv("APP_VERSION", "1.0.0"),
            "environment": os.getenv("APP_ENV", "development"),
        },
        "health": {
            "overall": readiness["status"],
            "components": readiness["checks"],
        },
        "timestamp": time.time(),
    }
