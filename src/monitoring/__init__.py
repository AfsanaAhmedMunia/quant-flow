"""Monitoring module for Quant-Flow.

Phase 6 - EPIC 6.2: Production Infrastructure.
"""

from src.monitoring.metrics import (
    CACHE_HIT_RATE,
    HTTP_REQUEST_DURATION,
    HTTP_REQUESTS_TOTAL,
    INDICATOR_CALCULATION_DURATION,
    SIGNALS_GENERATED,
    MetricsMiddleware,
    get_metrics,
    setup_metrics,
    track_cache_metrics,
    track_indicator_calculation,
    track_signal_generation,
)

__all__ = [
    "setup_metrics",
    "get_metrics",
    "MetricsMiddleware",
    "HTTP_REQUESTS_TOTAL",
    "HTTP_REQUEST_DURATION",
    "SIGNALS_GENERATED",
    "CACHE_HIT_RATE",
    "INDICATOR_CALCULATION_DURATION",
    "track_signal_generation",
    "track_cache_metrics",
    "track_indicator_calculation",
]
