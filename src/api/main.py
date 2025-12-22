"""FastAPI application entry point for Quant-Flow.

Phase 6 - EPIC 6.2: Production Infrastructure.
Main application setup with all routes, middleware, and lifecycle events.
"""

import logging
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.explanation import router as explanation_router
from src.api.health import router as health_router
from src.api.health import setup_graceful_shutdown
from src.api.routes import router as api_router
from src.monitoring.metrics import MetricsMiddleware, setup_metrics

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager.

    Handles startup and shutdown events.
    """
    # Startup
    logger.info("Starting Quant-Flow application...")

    # Initialize metrics
    app_version = os.getenv("APP_VERSION", "1.0.0")
    environment = os.getenv("APP_ENV", "development")
    setup_metrics(app_version=app_version, environment=environment)

    # Setup graceful shutdown handlers
    setup_graceful_shutdown()

    logger.info(f"Quant-Flow {app_version} started in {environment} mode")

    yield

    # Shutdown
    logger.info("Shutting down Quant-Flow application...")


# Create FastAPI application
app = FastAPI(
    title="Quant-Flow",
    description="Bangladesh Stock Market Signal Generation Platform",
    version=os.getenv("APP_VERSION", "1.0.0"),
    docs_url="/docs" if os.getenv("APP_ENV") != "production" else None,
    redoc_url="/redoc" if os.getenv("APP_ENV") != "production" else None,
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add metrics middleware
app.add_middleware(MetricsMiddleware)

# Include routers
app.include_router(health_router)
app.include_router(api_router)
app.include_router(explanation_router)


@app.get("/")
async def root() -> dict:
    """Root endpoint.

    Returns basic application information.
    """
    return {
        "name": "Quant-Flow",
        "description": "Bangladesh Stock Market Signal Generation Platform",
        "version": os.getenv("APP_VERSION", "1.0.0"),
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        reload=os.getenv("APP_ENV") == "development",
    )
