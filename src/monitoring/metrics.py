"""Prometheus metrics for Quant-Flow.

Phase 6 - EPIC 6.2: Production Infrastructure.
Provides comprehensive application metrics for monitoring and alerting.
"""

import time
from collections.abc import Callable
from functools import wraps
from typing import Any

from prometheus_client import (
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    multiprocess,
)
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# Create a custom registry for multiprocess mode support
REGISTRY = CollectorRegistry()

# =============================================================================
# HTTP Metrics
# =============================================================================

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"],
    registry=REGISTRY,
)

HTTP_REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
    registry=REGISTRY,
)

HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests in progress",
    ["method", "endpoint"],
    registry=REGISTRY,
)

# =============================================================================
# Signal Generation Metrics
# =============================================================================

SIGNALS_GENERATED = Counter(
    "quant_flow_signals_generated_total",
    "Total trading signals generated",
    ["signal_type", "ticker"],
    registry=REGISTRY,
)

SIGNAL_CONFIDENCE = Histogram(
    "quant_flow_signal_confidence",
    "Distribution of signal confidence scores",
    ["signal_type"],
    buckets=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
    registry=REGISTRY,
)

SIGNAL_GENERATION_DURATION = Histogram(
    "quant_flow_signal_generation_seconds",
    "Time to generate signals for a ticker",
    ["ticker"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
    registry=REGISTRY,
)

# =============================================================================
# Cache Metrics
# =============================================================================

CACHE_HIT_RATE = Gauge(
    "quant_flow_cache_hit_rate",
    "Cache hit rate (0-1)",
    ["cache_layer"],
    registry=REGISTRY,
)

CACHE_HITS = Counter(
    "quant_flow_cache_hits_total",
    "Total cache hits",
    ["cache_layer"],
    registry=REGISTRY,
)

CACHE_MISSES = Counter(
    "quant_flow_cache_misses_total",
    "Total cache misses",
    ["cache_layer"],
    registry=REGISTRY,
)

CACHE_SIZE = Gauge(
    "quant_flow_cache_size",
    "Current cache size (entries)",
    ["cache_layer"],
    registry=REGISTRY,
)

# =============================================================================
# Indicator Calculation Metrics
# =============================================================================

INDICATOR_CALCULATION_DURATION = Histogram(
    "quant_flow_indicator_calculation_seconds",
    "Time to calculate indicators",
    ["calculation_type", "ticker"],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0],
    registry=REGISTRY,
)

INCREMENTAL_CALCULATIONS = Counter(
    "quant_flow_incremental_calculations_total",
    "Total incremental indicator calculations",
    ["ticker"],
    registry=REGISTRY,
)

FULL_CALCULATIONS = Counter(
    "quant_flow_full_calculations_total",
    "Total full indicator calculations",
    ["ticker"],
    registry=REGISTRY,
)

# =============================================================================
# Market Regime Metrics
# =============================================================================

CURRENT_MARKET_REGIME = Gauge(
    "quant_flow_market_regime",
    "Current market regime (0=sideways, 1=bull, 2=bear, 3=volatile)",
    [],
    registry=REGISTRY,
)

REGIME_CONFIDENCE = Gauge(
    "quant_flow_regime_confidence",
    "Confidence in current market regime detection",
    [],
    registry=REGISTRY,
)

# =============================================================================
# Database Metrics
# =============================================================================

DB_QUERY_DURATION = Histogram(
    "quant_flow_db_query_seconds",
    "Database query duration in seconds",
    ["query_type", "table"],
    buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
    registry=REGISTRY,
)

DB_CONNECTIONS_IN_USE = Gauge(
    "quant_flow_db_connections_in_use",
    "Number of database connections currently in use",
    [],
    registry=REGISTRY,
)

# =============================================================================
# Celery Task Metrics
# =============================================================================

CELERY_TASKS_TOTAL = Counter(
    "quant_flow_celery_tasks_total",
    "Total Celery tasks executed",
    ["task_name", "status"],
    registry=REGISTRY,
)

CELERY_TASK_DURATION = Histogram(
    "quant_flow_celery_task_seconds",
    "Celery task execution duration",
    ["task_name"],
    buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0],
    registry=REGISTRY,
)

# =============================================================================
# Application Health Metrics
# =============================================================================

APP_INFO = Gauge(
    "quant_flow_app_info",
    "Application information",
    ["version", "environment"],
    registry=REGISTRY,
)

HEALTH_CHECK_STATUS = Gauge(
    "quant_flow_health_check_status",
    "Health check status (1=healthy, 0=unhealthy)",
    ["component"],
    registry=REGISTRY,
)


# =============================================================================
# Middleware
# =============================================================================


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to collect HTTP metrics."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and collect metrics."""
        method = request.method
        path = request.url.path

        # Normalize path for metrics (avoid high cardinality)
        endpoint = self._normalize_path(path)

        # Track in-progress requests
        HTTP_REQUESTS_IN_PROGRESS.labels(method=method, endpoint=endpoint).inc()

        start_time = time.time()

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception as e:
            status_code = 500
            raise e
        finally:
            duration = time.time() - start_time

            # Record metrics
            HTTP_REQUESTS_TOTAL.labels(
                method=method, endpoint=endpoint, status_code=status_code
            ).inc()
            HTTP_REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration)
            HTTP_REQUESTS_IN_PROGRESS.labels(method=method, endpoint=endpoint).dec()

        return response

    def _normalize_path(self, path: str) -> str:
        """Normalize path to avoid high cardinality metrics.

        Replaces dynamic segments with placeholders.
        """
        parts = path.strip("/").split("/")
        normalized = []

        for part in parts:
            # Replace UUIDs
            if len(part) == 36 and part.count("-") == 4:
                normalized.append("{uuid}")
            # Replace numeric IDs
            elif part.isdigit():
                normalized.append("{id}")
            # Replace dates (YYYY-MM-DD)
            elif len(part) == 10 and part.count("-") == 2:
                normalized.append("{date}")
            # Replace stock tickers (uppercase letters/numbers, 2-10 chars)
            elif part.isupper() and 2 <= len(part) <= 10:
                normalized.append("{ticker}")
            else:
                normalized.append(part)

        return "/" + "/".join(normalized) if normalized else "/"


# =============================================================================
# Helper Functions
# =============================================================================


def setup_metrics(app_version: str = "unknown", environment: str = "development") -> None:
    """Initialize application metrics.

    Args:
        app_version: Application version string.
        environment: Deployment environment (development, staging, production).
    """
    APP_INFO.labels(version=app_version, environment=environment).set(1)


def get_metrics() -> bytes:
    """Generate Prometheus metrics output.

    Returns:
        Prometheus metrics in text format.
    """
    try:
        # Try multiprocess mode first
        registry = CollectorRegistry()
        multiprocess.MultiProcessCollector(registry)
        return generate_latest(registry)
    except ValueError:
        # Fall back to single process mode
        return generate_latest(REGISTRY)


def track_signal_generation(
    signal_type: str, ticker: str, confidence: float, duration: float
) -> None:
    """Track signal generation metrics.

    Args:
        signal_type: Type of signal (buy, sell, hold).
        ticker: Stock ticker symbol.
        confidence: Signal confidence score (0-1).
        duration: Time taken to generate signal in seconds.
    """
    SIGNALS_GENERATED.labels(signal_type=signal_type, ticker=ticker).inc()
    SIGNAL_CONFIDENCE.labels(signal_type=signal_type).observe(confidence)
    SIGNAL_GENERATION_DURATION.labels(ticker=ticker).observe(duration)


def track_cache_metrics(layer: str, hits: int, misses: int, size: int | None = None) -> None:
    """Track cache performance metrics.

    Args:
        layer: Cache layer (l1, l2).
        hits: Number of cache hits.
        misses: Number of cache misses.
        size: Current cache size (optional).
    """
    CACHE_HITS.labels(cache_layer=layer).inc(hits)
    CACHE_MISSES.labels(cache_layer=layer).inc(misses)

    total = hits + misses
    if total > 0:
        hit_rate = hits / total
        CACHE_HIT_RATE.labels(cache_layer=layer).set(hit_rate)

    if size is not None:
        CACHE_SIZE.labels(cache_layer=layer).set(size)


def track_indicator_calculation(
    calculation_type: str, ticker: str, duration: float, is_incremental: bool = False
) -> None:
    """Track indicator calculation metrics.

    Args:
        calculation_type: Type of calculation (full, incremental).
        ticker: Stock ticker symbol.
        duration: Time taken in seconds.
        is_incremental: Whether this was an incremental calculation.
    """
    INDICATOR_CALCULATION_DURATION.labels(calculation_type=calculation_type, ticker=ticker).observe(
        duration
    )

    if is_incremental:
        INCREMENTAL_CALCULATIONS.labels(ticker=ticker).inc()
    else:
        FULL_CALCULATIONS.labels(ticker=ticker).inc()


def track_market_regime(regime_type: int, confidence: float) -> None:
    """Track market regime metrics.

    Args:
        regime_type: Regime type (0=sideways, 1=bull, 2=bear, 3=volatile).
        confidence: Detection confidence (0-1).
    """
    CURRENT_MARKET_REGIME.set(regime_type)
    REGIME_CONFIDENCE.set(confidence)


def track_db_query(query_type: str, table: str, duration: float) -> None:
    """Track database query metrics.

    Args:
        query_type: Type of query (select, insert, update, delete).
        table: Table name.
        duration: Query duration in seconds.
    """
    DB_QUERY_DURATION.labels(query_type=query_type, table=table).observe(duration)


def track_celery_task(task_name: str, status: str, duration: float) -> None:
    """Track Celery task metrics.

    Args:
        task_name: Name of the Celery task.
        status: Task status (success, failure, retry).
        duration: Task execution duration in seconds.
    """
    CELERY_TASKS_TOTAL.labels(task_name=task_name, status=status).inc()
    CELERY_TASK_DURATION.labels(task_name=task_name).observe(duration)


def update_health_status(component: str, is_healthy: bool) -> None:
    """Update health check status for a component.

    Args:
        component: Component name (database, redis, celery, etc.).
        is_healthy: Whether the component is healthy.
    """
    HEALTH_CHECK_STATUS.labels(component=component).set(1 if is_healthy else 0)


# =============================================================================
# Decorators
# =============================================================================


def timed_operation(metric: Histogram, **labels: Any) -> Callable:
    """Decorator to time operations and record to a histogram.

    Args:
        metric: Prometheus Histogram metric.
        **labels: Label values for the metric.

    Returns:
        Decorator function.
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.time()
            try:
                return func(*args, **kwargs)
            finally:
                duration = time.time() - start_time
                metric.labels(**labels).observe(duration)

        @wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            start_time = time.time()
            try:
                return await func(*args, **kwargs)
            finally:
                duration = time.time() - start_time
                metric.labels(**labels).observe(duration)

        if hasattr(func, "__await__"):
            return async_wrapper
        return wrapper

    return decorator
