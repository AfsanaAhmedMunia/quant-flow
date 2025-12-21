"""
Pytest configuration and base fixtures for Quant-Flow tests.

This file is automatically loaded by pytest and provides shared fixtures
for all test files.
"""

import os
import sys
from collections.abc import Generator
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

import pytest

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


# =============================================================================
# Pytest Configuration
# =============================================================================


def pytest_configure(config):
    """Configure pytest with custom markers and settings."""
    config.addinivalue_line("markers", "unit: Unit tests - test individual components in isolation")
    config.addinivalue_line(
        "markers", "integration: Integration tests - test component interactions"
    )
    config.addinivalue_line("markers", "performance: Performance/benchmark tests")
    config.addinivalue_line("markers", "slow: Slow-running tests (deselect with \"-m 'not slow'\")")
    config.addinivalue_line("markers", "critical: Critical path tests that must always pass")


# =============================================================================
# Environment Fixtures
# =============================================================================


@pytest.fixture(scope="session")
def test_env():
    """Set up test environment variables."""
    os.environ["APP_ENV"] = "testing"
    os.environ["DATABASE_URL"] = "postgresql://test:test@localhost:5432/test_db"
    os.environ["REDIS_URL"] = "redis://localhost:6379/15"  # Use DB 15 for testing
    os.environ["DEBUG"] = "true"
    os.environ["LOG_LEVEL"] = "DEBUG"
    return os.environ


@pytest.fixture(scope="session")
def test_data_dir() -> Path:
    """Path to test fixtures directory."""
    return Path(__file__).parent / "fixtures"


# =============================================================================
# Database Fixtures
# =============================================================================


@pytest.fixture(scope="function")
def db_session():
    """
    Provide a database session for testing.

    This is a placeholder - will be implemented when SQLAlchemy models are created.
    """
    # TODO: Implement actual database session when models are ready
    mock_session = Mock()
    mock_session.add = Mock()
    mock_session.commit = Mock()
    mock_session.rollback = Mock()
    mock_session.query = Mock()
    yield mock_session
    mock_session.close = Mock()


@pytest.fixture(scope="function")
def clean_db(db_session):
    """
    Provide a clean database for each test.

    Rolls back all changes after the test.
    """
    yield db_session
    db_session.rollback()


# =============================================================================
# Sample Data Fixtures
# =============================================================================


@pytest.fixture
def sample_stock_data():
    """
    Sample stock data for GP (Grameenphone) - DSE stock.

    Returns a list of dictionaries with OHLCV data.
    """
    base_date = datetime(2024, 1, 1)
    data = []

    for i in range(220):  # 220 days for proper 200-day MA calculation
        date = base_date + timedelta(days=i)
        # Skip weekends
        if date.weekday() >= 5:
            continue

        # Generate realistic price data with some trend
        base_price = 300.0
        trend = i * 0.5  # Upward trend
        open_price = base_price + trend + (i % 5) - 2
        close_price = open_price + (i % 7) - 3
        high_price = max(open_price, close_price) + (i % 3)
        low_price = min(open_price, close_price) - (i % 2)
        volume = 1000000 + (i % 10) * 50000

        data.append(
            {
                "date": date,
                "symbol": "GP",
                "open": round(open_price, 2),
                "high": round(high_price, 2),
                "low": round(low_price, 2),
                "close": round(close_price, 2),
                "volume": volume,
            }
        )

    return data


@pytest.fixture
def sample_stock_data_sparse():
    """
    Sample stock data with missing values to test sparse data handling.
    """
    base_date = datetime(2024, 1, 1)
    data = []

    for i in range(100):
        # Skip every 10th day to create gaps
        if i % 10 == 0:
            continue

        date = base_date + timedelta(days=i)
        if date.weekday() >= 5:
            continue

        data.append(
            {
                "date": date,
                "symbol": "SQURPHARMA",
                "open": 200.0 + i * 0.2,
                "high": 205.0 + i * 0.2,
                "low": 195.0 + i * 0.2,
                "close": 202.0 + i * 0.2,
                "volume": 500000,
            }
        )

    return data


@pytest.fixture
def sample_indicators():
    """
    Sample pre-calculated technical indicators for testing.
    """
    return {
        "symbol": "GP",
        "date": datetime(2024, 6, 1),
        "rsi_14": 65.4,
        "macd": 2.3,
        "macd_signal": 1.8,
        "macd_hist": 0.5,
        "stoch_k": 72.1,
        "stoch_d": 68.5,
        "atr_14": 8.5,
        "bbands_upper": 325.0,
        "bbands_middle": 310.0,
        "bbands_lower": 295.0,
        "sma_5": 308.2,
        "sma_20": 305.1,
        "sma_50": 298.5,
        "sma_200": 285.3,
    }


# =============================================================================
# Mock Fixtures
# =============================================================================


@pytest.fixture
def mock_ollama():
    """
    Mock Ollama LLM responses for testing.

    Returns a mock that simulates Ollama API responses.
    """
    mock = Mock()
    mock.generate = Mock(
        return_value={
            "response": "This is a bullish signal based on RSI crossover.",
            "model": "qwen3:1.7b",
            "created_at": datetime.now().isoformat(),
        }
    )
    return mock


@pytest.fixture
def mock_redis():
    """
    Mock Redis client for testing cache operations.
    """
    cache = {}

    class MockRedis:
        def get(self, key):
            return cache.get(key)

        def set(self, key, value, ex=None):
            cache[key] = value

        def delete(self, key):
            if key in cache:
                del cache[key]

        def exists(self, key):
            return key in cache

        def flushdb(self):
            cache.clear()

    return MockRedis()


@pytest.fixture
def mock_celery_task():
    """
    Mock Celery task for testing asynchronous operations.
    """
    mock = Mock()
    mock.delay = Mock(return_value=Mock(id="test-task-id", status="PENDING"))
    mock.apply_async = Mock(return_value=Mock(id="test-task-id", status="PENDING"))
    return mock


# =============================================================================
# Configuration Fixtures
# =============================================================================


@pytest.fixture
def sample_config():
    """
    Sample configuration for agents and analysis.
    """
    return {
        "timeout": 30,
        "retry_count": 2,
        "verbose": False,
        "confidence_threshold": 0.6,
        "enable_llm": False,  # Disable LLM for faster tests
        "cache_enabled": True,
    }


@pytest.fixture
def sample_stock_profile():
    """
    Sample stock profile with calibrated thresholds.
    """
    return {
        "symbol": "GP",
        "sector": "Telecommunication",
        "avg_volume": 1500000,
        "volatility_percentile": 45.2,
        "liquidity_score": 8.5,
        "rsi_oversold": 28.0,
        "rsi_overbought": 72.0,
        "momentum_threshold": 0.65,
        "last_updated": datetime.now(),
    }


# =============================================================================
# Utility Fixtures
# =============================================================================


@pytest.fixture
def temp_directory(tmp_path: Path) -> Generator[Path, None, None]:
    """
    Provide a temporary directory for test file operations.

    Automatically cleaned up after the test.
    """
    test_dir = tmp_path / "quant_flow_test"
    test_dir.mkdir(exist_ok=True)
    yield test_dir
    # Cleanup happens automatically via tmp_path


@pytest.fixture
def capture_logs(caplog):
    """
    Capture log messages for assertion in tests.

    Usage:
        def test_something(capture_logs):
            logger.info("Test message")
            assert "Test message" in capture_logs.text
    """
    return caplog


# =============================================================================
# Performance Test Fixtures
# =============================================================================


@pytest.fixture
def benchmark_config():
    """
    Configuration for performance benchmarks.
    """
    return {
        "max_time_ms": 500,  # Maximum time allowed in milliseconds
        "iterations": 100,
        "warmup_iterations": 10,
    }


# =============================================================================
# Async Fixtures (for async tests)
# =============================================================================


@pytest.fixture
def event_loop():
    """
    Provide an event loop for async tests.

    Required for pytest-asyncio.
    """
    import asyncio

    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# =============================================================================
# Cleanup Fixtures
# =============================================================================


@pytest.fixture(scope="function", autouse=True)
def reset_environment():
    """
    Reset environment between tests.

    This fixture runs automatically for every test.
    """
    # Setup: Clear any global state before test
    yield
    # Teardown: Clean up after test
    # Add any necessary cleanup here
