"""API module for Quant-Flow.

Provides REST API endpoints for signals, backtesting, health checks, and explanations.
"""

from src.api.explanation import router as explanation_router
from src.api.health import router as health_router
from src.api.health import setup_graceful_shutdown
from src.api.routes import router as api_router

__all__ = [
    "api_router",
    "explanation_router",
    "health_router",
    "setup_graceful_shutdown",
]
