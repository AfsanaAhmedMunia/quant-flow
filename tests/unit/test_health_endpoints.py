"""Unit tests for health check endpoints.

Tests for Phase 6 EPIC 6.2: Health Check Endpoints.
"""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create test client for API."""
    from src.api.main import app

    return TestClient(app)


class TestHealthEndpoint:
    """Test /health endpoint."""

    def test_health_returns_200(self, client):
        """Test health endpoint returns 200."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_returns_healthy_status(self, client):
        """Test health endpoint returns healthy status."""
        response = client.get("/health")
        data = response.json()

        assert data["status"] == "healthy"
        assert "service" in data
        assert data["service"] == "quant-flow"

    def test_health_includes_version(self, client):
        """Test health endpoint includes version."""
        response = client.get("/health")
        data = response.json()

        assert "version" in data

    def test_health_includes_timestamp(self, client):
        """Test health endpoint includes timestamp."""
        response = client.get("/health")
        data = response.json()

        assert "timestamp" in data
        assert isinstance(data["timestamp"], (int, float))


class TestReadinessEndpoint:
    """Test /ready endpoint."""

    @patch("src.api.health._check_database")
    @patch("src.api.health._check_redis")
    @patch("src.api.health._check_celery")
    def test_ready_all_healthy(self, mock_celery, mock_redis, mock_db, client):
        """Test ready endpoint when all checks pass."""
        mock_db.return_value = {"healthy": True, "latency_ms": 5.0}
        mock_redis.return_value = {"healthy": True, "latency_ms": 1.0}
        mock_celery.return_value = {"healthy": True, "worker_count": 2}

        response = client.get("/ready")
        data = response.json()

        assert response.status_code == 200
        assert data["status"] == "ready"
        assert "checks" in data

    @patch("src.api.health._check_database")
    @patch("src.api.health._check_redis")
    @patch("src.api.health._check_celery")
    def test_ready_db_unhealthy(self, mock_celery, mock_redis, mock_db, client):
        """Test ready endpoint when database is unhealthy."""
        mock_db.return_value = {"healthy": False, "message": "Connection failed"}
        mock_redis.return_value = {"healthy": True, "latency_ms": 1.0}
        mock_celery.return_value = {"healthy": True, "worker_count": 2}

        response = client.get("/ready")
        data = response.json()

        assert response.status_code == 200
        assert data["status"] == "not_ready"
        assert data["checks"]["database"]["healthy"] is False


class TestLivenessEndpoint:
    """Test /live endpoint."""

    def test_live_returns_200(self, client):
        """Test liveness endpoint returns 200."""
        response = client.get("/live")
        assert response.status_code == 200

    def test_live_returns_alive(self, client):
        """Test liveness endpoint returns alive status."""
        response = client.get("/live")
        data = response.json()

        assert data["alive"] is True
        assert data["status"] == "alive"


class TestMetricsEndpoint:
    """Test /metrics endpoint."""

    def test_metrics_returns_200(self, client):
        """Test metrics endpoint returns 200."""
        response = client.get("/metrics")
        assert response.status_code == 200

    def test_metrics_returns_prometheus_format(self, client):
        """Test metrics endpoint returns Prometheus format."""
        response = client.get("/metrics")

        # Prometheus format uses text/plain
        content_type = response.headers.get("content-type", "")
        assert "text/plain" in content_type or "text/openmetrics" in content_type

    def test_metrics_contains_http_metrics(self, client):
        """Test metrics contains HTTP request metrics."""
        # First make a request to generate metrics
        client.get("/health")

        response = client.get("/metrics")
        content = response.text

        # Should contain HTTP metrics
        assert "http_request" in content.lower() or "quant_flow" in content.lower()


class TestStatusEndpoint:
    """Test /status endpoint."""

    @patch("src.api.health._check_database")
    @patch("src.api.health._check_redis")
    @patch("src.api.health._check_celery")
    def test_status_returns_summary(self, mock_celery, mock_redis, mock_db, client):
        """Test status endpoint returns comprehensive summary."""
        mock_db.return_value = {"healthy": True, "latency_ms": 5.0}
        mock_redis.return_value = {"healthy": True, "latency_ms": 1.0}
        mock_celery.return_value = {"healthy": True, "worker_count": 2}

        response = client.get("/status")
        data = response.json()

        assert response.status_code == 200
        assert "application" in data
        assert "health" in data
        assert data["application"]["name"] == "quant-flow"


class TestStartupEndpoint:
    """Test /startup endpoint."""

    @patch("src.api.health.get_db_context")
    def test_startup_db_connected(self, mock_db_context, client):
        """Test startup endpoint when database is connected."""
        mock_session = MagicMock()
        mock_db_context.return_value.__enter__ = MagicMock(return_value=mock_session)
        mock_db_context.return_value.__exit__ = MagicMock(return_value=False)

        response = client.get("/startup")
        data = response.json()

        assert response.status_code == 200
        assert "database_connected" in data


class TestRootEndpoint:
    """Test root endpoint."""

    def test_root_returns_app_info(self, client):
        """Test root endpoint returns application info."""
        response = client.get("/")
        data = response.json()

        assert response.status_code == 200
        assert data["name"] == "Quant-Flow"
        assert "description" in data
        assert "version" in data
